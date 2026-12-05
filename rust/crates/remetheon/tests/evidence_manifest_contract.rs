use remetheon::{audit_evidence, sha256_bytes};
use serde_json::{json, Value};
use std::{fs, path::{Path, PathBuf}, sync::atomic::{AtomicUsize, Ordering}};

static NEXT: AtomicUsize = AtomicUsize::new(0);

struct Fixture(PathBuf);
impl Fixture {
    fn new() -> Self {
        let path = std::env::temp_dir().join(format!(
            "remetheon-manifest-{}-{}",
            std::process::id(),
            NEXT.fetch_add(1, Ordering::Relaxed)
        ));
        fs::create_dir_all(&path).unwrap();
        Self(path)
    }
    fn write_manifest(&self, value: &Value) {
        fs::write(self.0.join("manifest.json"), serde_json::to_vec(value).unwrap()).unwrap();
    }
}
impl Drop for Fixture {
    fn drop(&mut self) { let _ = fs::remove_dir_all(&self.0); }
}

fn complete_manifest(root: &Path) -> Value {
    let roles = ["source", "analysis", "verification", "review", "export"];
    let mut records = Vec::new();
    for (i, role) in roles.iter().enumerate() {
        let name = format!("{role}.txt");
        let bytes = format!("artifact-{role}").into_bytes();
        fs::write(root.join(&name), &bytes).unwrap();
        let depends_on: Vec<&str> = if i == 0 { vec![] } else { vec![roles[i - 1]] };
        records.push(json!({
            "kind": role, "state": "recorded", "path": name,
            "sha256": sha256_bytes(&bytes), "depends_on": depends_on
        }));
    }
    json!({
        "schema_version": "research_evidence_manifest/1",
        "claim_id": "claim-42",
        "source_commit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "scope": "fixture contract test",
        "records": records
    })
}

#[test]
fn complete_manifest_with_matching_artifacts_audits_cleanly() {
    let fixture = Fixture::new();
    let manifest = complete_manifest(&fixture.0);
    fixture.write_manifest(&manifest);
    let report = audit_evidence(&fixture.0);
    assert!(report.structural_lineage_complete, "{:?}", report.errors);
    assert_eq!(report.status, "structural_lineage_complete");
    assert!(!report.mathematical_truth_verified);
    assert!(!report.external_validation_established);
}

#[test]
fn artifact_digest_mismatch_fails_closed() {
    let fixture = Fixture::new();
    let manifest = complete_manifest(&fixture.0);
    fs::write(fixture.0.join("source.txt"), b"changed after manifest").unwrap();
    fixture.write_manifest(&manifest);
    let report = audit_evidence(&fixture.0);
    assert!(!report.structural_lineage_complete);
    assert!(report.errors.iter().any(|e| e.contains("digest mismatch")));
}

#[test]
fn pending_role_and_missing_manifest_fail_closed() {
    let fixture = Fixture::new();
    let mut manifest = complete_manifest(&fixture.0);
    manifest["records"][4] = json!({
        "kind": "export", "state": "pending", "path": null,
        "sha256": null, "depends_on": ["review"]
    });
    fixture.write_manifest(&manifest);
    let report = audit_evidence(&fixture.0);
    assert!(!report.structural_lineage_complete);
    assert!(report.errors.iter().any(|e| e.contains("remains pending")));

    let absent = Fixture::new();
    let missing = audit_evidence(&absent.0);
    assert!(!missing.structural_lineage_complete);
    assert!(missing.errors.iter().any(|e| e.contains("manifest missing")));
}

#[test]
fn strict_schema_and_unsafe_artifact_paths_are_rejected() {
    let fixture = Fixture::new();
    let mut manifest = complete_manifest(&fixture.0);
    manifest["unexpected"] = json!(true);
    fixture.write_manifest(&manifest);
    assert!(!audit_evidence(&fixture.0).structural_lineage_complete);

    let mut manifest = complete_manifest(&fixture.0);
    manifest["records"][0]["path"] = json!("../outside.txt");
    fixture.write_manifest(&manifest);
    let report = audit_evidence(&fixture.0);
    assert!(!report.structural_lineage_complete);
    assert!(report.errors.iter().any(|e| e.contains("unsafe artifact path")));
}
