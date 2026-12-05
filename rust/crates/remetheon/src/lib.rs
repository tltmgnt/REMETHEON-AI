//! Rust-native deterministic and evidence-aware core for REMETHEON.
//! Hashes establish byte integrity only; AI output remains explicitly unverified.

use serde::{Deserialize, Serialize};
use num_bigint::BigInt;
use num_integer::Integer;
use num_traits::{One, Signed, Zero};
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::{env, fs, path::{Path, PathBuf}};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ReasoningResult {
    pub problem: String,
    pub domain: String,
    pub answer: String,
    pub explanation: String,
    pub verification_status: String,
    pub evidence: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct LinearResult {
    #[serde(skip_serializing_if = "Option::is_none")]
    pub equation: Option<String>,
    pub answer: String,
    pub verification_status: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub explanation: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub verification_method: Option<String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Rational {
    pub numerator: BigInt,
    pub denominator: BigInt,
}

impl Rational {
    pub fn new(n: BigInt, d: BigInt) -> Result<Self, String> {
        if d.is_zero() { return Err("division by zero".into()); }
        let (mut n, mut d) = (n, d);
        if d.is_negative() { n = -n; d = -d; }
        let gcd = n.gcd(&d);
        Ok(Self { numerator: n / &gcd, denominator: d / gcd })
    }

    fn checked_sub_div(c: &BigInt, b: &BigInt, a: &BigInt) -> Result<Self, String> {
        Self::new(c - b, a.clone())
    }

    pub fn display(&self) -> String {
        if self.denominator.is_one() { self.numerator.to_string() }
        else { format!("{}/{}", self.numerator, self.denominator) }
    }
}

fn signed_integer(text: &str) -> Option<BigInt> {
    if text.is_empty() || text == "+" || text == "-" { return None; }
    text.parse::<BigInt>().ok()
}

/// Match the Python MathEngine's supported integer linear-equation grammar.
pub fn solve_linear(input: &str) -> Result<LinearResult, String> {
    let compact: String = input.chars().filter(|c| !c.is_ascii_whitespace()).collect();
    let (lhs, rhs) = compact.split_once('=').ok_or("Unsupported equation. Example: 2x + 5 = 13")?;
    if rhs.contains('=') { return Err("Unsupported equation. Example: 2x + 5 = 13".into()); }
    let c = signed_integer(rhs).ok_or("Unsupported equation. Example: 2x + 5 = 13")?;
    let (coefficient, rest) = lhs.split_once('x').ok_or("Unsupported equation. Example: 2x + 5 = 13")?;
    if rest.contains('x') { return Err("Unsupported equation. Example: 2x + 5 = 13".into()); }
    let coefficient = coefficient.strip_suffix('*').unwrap_or(coefficient);
    if !coefficient.chars().all(|ch| ch.is_ascii_digit() || ch == '+' || ch == '-')
        || coefficient.matches('+').count() + coefficient.matches('-').count() > 1 {
        return Err("Unsupported equation. Example: 2x + 5 = 13".into());
    }
    let a = if coefficient.is_empty() || coefficient == "+" { BigInt::one() }
        else if coefficient == "-" { -BigInt::one() }
        else { signed_integer(coefficient).ok_or("Unsupported equation. Example: 2x + 5 = 13")? };
    let b = if rest.is_empty() { BigInt::zero() } else {
        if !(rest.starts_with('+') || rest.starts_with('-')) || rest.len() < 2
            || !rest[1..].chars().all(|ch| ch.is_ascii_digit()) {
            return Err("Unsupported equation. Example: 2x + 5 = 13".into());
        }
        signed_integer(rest).ok_or("Unsupported equation. Example: 2x + 5 = 13")?
    };
    if a.is_zero() {
        return Ok(LinearResult {
            equation: None,
            answer: if b == c { "Infinitely many solutions" } else { "No solution" }.into(),
            verification_status: "verified".into(),
            explanation: None,
            verification_method: None,
        });
    }
    let x = Rational::checked_sub_div(&c, &b, &a)?;
    let verified = &a * &x.numerator + &b * &x.denominator == &c * &x.denominator;
    Ok(LinearResult {
        equation: Some(input.into()),
        answer: x.display(),
        verification_status: if verified { "verified" } else { "failed" }.into(),
        explanation: Some(format!("Subtract {} from both sides, then divide by {}.", b, a)),
        verification_method: Some("Exact substitution using rational arithmetic".into()),
    })
}

pub fn canonical_json(value: &Value) -> Result<Vec<u8>, String> {
    fn validate(v: &Value) -> Result<(), String> {
        match v {
            Value::Null | Value::Bool(_) | Value::String(_) | Value::Number(_) => Ok(()),
            Value::Array(a) => a.iter().try_for_each(validate),
            Value::Object(m) => m.values().try_for_each(validate),
        }
    }
    validate(value)?;
    // serde_json's default map is ordered lexicographically; compact output is canonical for this schema.
    serde_json::to_vec(value).map_err(|e| e.to_string())
}
pub fn sha256_bytes(bytes: &[u8]) -> String { hex::encode(Sha256::digest(bytes)) }
pub fn digest_json(value: &Value) -> Result<String, String> { Ok(sha256_bytes(&canonical_json(value)?)) }

#[derive(Debug, Serialize)]
pub struct AuditReport {
    pub schema_version: &'static str,
    pub status: String,
    pub errors: Vec<String>,
    pub structural_lineage_complete: bool,
    pub mathematical_truth_verified: bool,
    pub external_validation_established: bool,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Manifest { schema_version: String, claim_id: String, source_commit: String, scope: String, records: Vec<Record> }
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Record { kind: String, state: String, path: Option<String>, sha256: Option<String>, depends_on: Vec<String> }

/// Read-only fail-closed audit of the Python evidence-manifest/1 contract.
/// It verifies declared lineage and bytes only; it does not certify truth or provenance.
pub fn audit_evidence(root: &Path) -> AuditReport {
    use std::collections::HashSet;
    let mut errors = Vec::new();
    let root = root.to_path_buf();
    let raw = match fs::read(root.join("manifest.json")) {
        Ok(b) if b.len() <= 1_048_576 => b,
        Ok(_) => { errors.push("manifest size limit exceeded".into()); return audit_result(errors,false); },
        Err(_) => { errors.push("manifest missing or unreadable".into()); return audit_result(errors,false); }
    };
    let manifest: Manifest = match serde_json::from_slice(&raw) {
        Ok(m) => m, Err(_) => { errors.push("manifest invalid or violates exact schema".into()); return audit_result(errors,false); }
    };
    if manifest.schema_version != "research_evidence_manifest/1" { errors.push("unsupported manifest schema".into()); }
    if !valid_ident(&manifest.claim_id) { errors.push("invalid claim_id".into()); }
    if manifest.source_commit.len()!=40 || !manifest.source_commit.bytes().all(|b|b.is_ascii_hexdigit()&&!b.is_ascii_uppercase()) { errors.push("invalid source_commit".into()); }
    if manifest.scope.trim().is_empty() { errors.push("missing scope".into()); }
    let roles = ["source","analysis","verification","review","export"];
    let mut seen = HashSet::new(); let mut paths=HashSet::new();
    for rec in &manifest.records {
        if !roles.contains(&rec.kind.as_str()) || !seen.insert(rec.kind.as_str()) { errors.push(format!("unknown or duplicate role: {}",rec.kind)); continue; }
        let predecessor=match rec.kind.as_str(){"source"=>None,"analysis"=>Some("source"),"verification"=>Some("analysis"),"review"=>Some("verification"),"export"=>Some("review"),_=>None};
        let expected:Vec<String>=predecessor.into_iter().map(str::to_string).collect();
        if rec.depends_on!=expected {errors.push(format!("invalid dependency for {}",rec.kind));}
        if rec.state=="pending" {
            if rec.path.is_some()||rec.sha256.is_some(){errors.push(format!("pending role {} claims artifact",rec.kind));}
            errors.push(format!("role {} remains pending",rec.kind));continue;
        }
        if rec.state!="recorded" {errors.push(format!("invalid state for {}",rec.kind));continue;}
        let (Some(name),Some(expected_hash))=(&rec.path,&rec.sha256) else {errors.push(format!("{} lacks path/hash",rec.kind));continue;};
        if name.is_empty()||name.len()>256||name.contains('\\')||name=="manifest.json"||!paths.insert(name.clone()) {errors.push(format!("unsafe or duplicate artifact path: {name}"));continue;}
        let rel=Path::new(name);
        if rel.is_absolute()||rel.components().any(|c|!matches!(c,std::path::Component::Normal(_))){errors.push(format!("unsafe artifact path: {name}"));continue;}
        if expected_hash.len()!=64||!expected_hash.bytes().all(|b|b.is_ascii_hexdigit()&&!b.is_ascii_uppercase()){errors.push(format!("invalid SHA-256 for {name}"));continue;}
        let mut path=root.clone();let mut unsafe_link=false;
        for component in rel.components(){if let std::path::Component::Normal(part)=component{path.push(part);if fs::symlink_metadata(&path).map(|m|m.file_type().is_symlink()).unwrap_or(false){unsafe_link=true;break;}}}
        if unsafe_link {errors.push(format!("symlink forbidden: {name}"));continue;}
        match fs::symlink_metadata(&path){
            Ok(meta) if !meta.is_file()=>errors.push(format!("artifact is not regular: {name}")),
            Ok(meta) if meta.len()>32*1024*1024=>errors.push(format!("artifact size limit exceeded: {name}")),
            Ok(_)=>match fs::read(&path){Ok(bytes) if sha256_bytes(&bytes)==*expected_hash=>{},Ok(_)=>errors.push(format!("digest mismatch: {name}")),Err(_)=>errors.push(format!("artifact unreadable: {name}"))},
            Err(_)=>errors.push(format!("artifact missing: {name}")),
        }
    }
    for role in roles {if !seen.contains(role){errors.push(format!("missing role: {role}"));}}
    audit_result(errors,true)
}
fn valid_ident(s:&str)->bool{
    let b=s.as_bytes();!b.is_empty()&&b.len()<=64&&b[0].is_ascii_lowercase()&&b.iter().all(|c|c.is_ascii_lowercase()||c.is_ascii_digit()||*c==b'_'||*c==b'-')
}
fn audit_result(errors: Vec<String>, parsed: bool) -> AuditReport {
    let complete = parsed && errors.is_empty();
    AuditReport { schema_version: "research_evidence_audit/1", status: if complete {"structural_lineage_complete"} else {"incomplete_or_invalid"}.into(), errors, structural_lineage_complete: complete, mathematical_truth_verified: false, external_validation_established: false }
}

/// Extract and normalize the Responses API output text, matching Python's output_text contract.
pub fn parse_response_output(response: &Value) -> Result<String, String> {
    let mut answer = String::new();
    if let Some(outputs) = response["output"].as_array() {
        for item in outputs {
            if let Some(content) = item["content"].as_array() {
                for part in content {
                    if part["type"] == "output_text" {
                        if let Some(text) = part["text"].as_str() {
                            answer.push_str(text);
                        }
                    }
                }
            }
        }
    }
    let answer = answer.trim().to_string();
    if answer.is_empty() {
        return Err("AI model returned an empty response.".into());
    }
    Ok(answer)
}

pub fn ai_solve(problem: &str, domain: &str) -> Result<ReasoningResult, String> {
    if problem.trim().is_empty() { return Err("problem must be nonempty".into()); }
    let key = env::var("OPENAI_API_KEY").map_err(|_| "OPENAI_API_KEY is not configured".to_string())?;
    let model = env::var("REMETHEON_AI_MODEL").or_else(|_| env::var("MATHOS_AI_MODEL")).unwrap_or_else(|_| "gpt-4.1-mini".into());
    let client = reqwest::blocking::Client::builder()
        .connect_timeout(std::time::Duration::from_secs(10))
        .timeout(std::time::Duration::from_secs(45))
        .build().map_err(|e| format!("AI client configuration failed: {e}"))?;
    let response: Value = client.post("https://api.openai.com/v1/responses")
        .bearer_auth(key).json(&serde_json::json!({"model":model,"instructions":"You are the REMETHEON reasoning assistant. Explain assumptions and limitations. Never claim proof or independent verification unless performed; state uncertainty.","input":format!("Domain: {domain}\nProblem: {problem}")}))
        .send().map_err(|e| format!("AI request failed: {e}"))?
        .error_for_status().map_err(|e| format!("AI provider returned an error: {e}"))?
        .json().map_err(|e| format!("AI response JSON invalid: {e}"))?;
    let answer = parse_response_output(&response)?;
    Ok(ReasoningResult { problem: problem.into(), domain: domain.into(), answer, explanation: "Generated by an AI model; independent verification has not been performed.".into(), verification_status: "unverified".into(), evidence: vec![format!("Model: {model}"), "AI-generated response only".into()] })
}


pub mod efo;

pub mod memory;
