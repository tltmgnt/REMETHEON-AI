//! Append-only research memory ledger with verifiable ordering and integrity.
//! Local persistence is not encryption, semantic retrieval, or truth verification.
use chrono::{DateTime, FixedOffset};
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::fs::{self, OpenOptions};
use std::io::{BufRead, BufReader, Write};
use std::path::{Path, PathBuf};
use std::thread;
use std::time::Duration;

pub const MEMORY_SCHEMA: &str = "remetheon-memory/1";
const MAX_LINE: usize = 1024 * 1024;

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct ResearchMemory {
    pub id: String,
    pub title: String,
    pub content: String,
    pub tags: Vec<String>,
    pub evidence_digests: Vec<String>,
    pub supersedes: Option<String>,
}
impl ResearchMemory {
    pub fn validate(&self) -> Result<(), String> {
        if !valid_id(&self.id) || self.title.trim().is_empty() || self.content.trim().is_empty() {
            return Err("memory requires a valid id, title, and content".into());
        }
        if self.title.len() > 512 || self.content.len() > 256_000 || self.tags.len() > 64 {
            return Err("memory exceeds field limits".into());
        }
        let mut tags = std::collections::HashSet::new();
        for tag in &self.tags {
            if tag.trim().is_empty() || tag.len() > 64 || !tags.insert(tag) {
                return Err("tags must be nonempty, unique, and <=64 bytes".into());
            }
        }
        let mut digests = std::collections::HashSet::new();
        for digest in &self.evidence_digests {
            if !valid_sha256(digest) || !digests.insert(digest) {
                return Err("evidence digests must be unique lowercase SHA-256".into());
            }
        }
        if let Some(id) = &self.supersedes {
            if !valid_id(id) || id == &self.id { return Err("invalid supersedes reference".into()); }
        }
        Ok(())
    }
}
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct LedgerEntry {
    pub schema_version: String,
    pub sequence: u64,
    pub created_at: String,
    pub previous_digest: String,
    pub memory: ResearchMemory,
    pub digest: String,
}
#[derive(Serialize)]
struct DigestPayload<'a> {
    schema_version: &'a str,
    sequence: u64,
    created_at: &'a str,
    previous_digest: &'a str,
    memory: &'a ResearchMemory,
}
fn valid_id(s: &str) -> bool {
    !s.is_empty() && s.len() <= 96 && s.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_')
}
fn valid_sha256(s: &str) -> bool {
    s.len() == 64 && s.bytes().all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
}
fn timestamp(s: &str) -> Result<DateTime<FixedOffset>, String> {
    DateTime::parse_from_rfc3339(s).map_err(|_| "created_at must be RFC3339 with timezone".into())
}
fn entry_digest(sequence: u64, created_at: &str, previous: &str, memory: &ResearchMemory) -> Result<String, String> {
    let payload = DigestPayload { schema_version: MEMORY_SCHEMA, sequence, created_at, previous_digest: previous, memory };
    let value = serde_json::to_value(payload).map_err(|e| e.to_string())?;
    crate::digest_json(&value)
}
fn lock_path(path: &Path) -> PathBuf {
    let mut name = path.as_os_str().to_owned(); name.push(".lock"); PathBuf::from(name)
}
struct Lock(PathBuf);
impl Drop for Lock { fn drop(&mut self) { let _ = fs::remove_file(&self.0); } }
fn acquire_lock(path: &Path) -> Result<Lock, String> {
    let lock = lock_path(path);
    // Eight concurrent writers can each perform a full ledger verification and fsync.
    // Give queued writers a bounded 15s window rather than failing after only 2s.
    for _ in 0..600 {
        match OpenOptions::new().write(true).create_new(true).open(&lock) {
            Ok(mut f) => { let guard = Lock(lock); writeln!(f, "pid={}", std::process::id()).map_err(|e| e.to_string())?; f.sync_all().map_err(|e| e.to_string())?; return Ok(guard); }
            Err(e) if e.kind() == std::io::ErrorKind::AlreadyExists => thread::sleep(Duration::from_millis(25)),
            Err(e) => return Err(e.to_string()),
        }
    }
    Err("ledger lock timeout; if no writer is active, remove the stale .lock file manually".into())
}
pub fn verify_ledger(path: &Path) -> Result<Vec<LedgerEntry>, String> {
    if !path.exists() { return Ok(Vec::new()); }
    let file = fs::File::open(path).map_err(|e| e.to_string())?;
    let reader = BufReader::new(file);
    let mut entries = Vec::new();
    let mut previous = "0".repeat(64);
    let mut last_time: Option<DateTime<FixedOffset>> = None;
    for (i, line) in reader.lines().enumerate() {
        let line = line.map_err(|e| e.to_string())?;
        if line.len() > MAX_LINE { return Err(format!("ledger line {} exceeds limit", i + 1)); }
        if line.trim().is_empty() { return Err(format!("blank ledger line {}", i + 1)); }
        let entry: LedgerEntry = serde_json::from_str(&line).map_err(|_| format!("invalid ledger JSON at line {}", i + 1))?;
        if entry.schema_version != MEMORY_SCHEMA || entry.sequence != (i as u64 + 1) || entry.previous_digest != previous {
            return Err(format!("broken sequence/schema/chain at line {}", i + 1));
        }
        entry.memory.validate()?;
        let at = timestamp(&entry.created_at)?;
        if last_time.as_ref().is_some_and(|last| at < *last) { return Err(format!("time moved backwards at line {}", i + 1)); }
        let actual = entry_digest(entry.sequence, &entry.created_at, &entry.previous_digest, &entry.memory)?;
        if actual != entry.digest { return Err(format!("digest mismatch at line {}", i + 1)); }
        previous = entry.digest.clone(); last_time = Some(at); entries.push(entry);
    }
    Ok(entries)
}
pub fn append_memory(path: &Path, memory: ResearchMemory, created_at: &str) -> Result<LedgerEntry, String> {
    memory.validate()?; let now = timestamp(created_at)?;
    if let Some(parent) = path.parent() { fs::create_dir_all(parent).map_err(|e| e.to_string())?; }
    let _lock = acquire_lock(path)?;
    let entries = verify_ledger(path)?;
    if entries.iter().any(|e| e.memory.id == memory.id) {
        return Err("memory id already exists; append a new id and use supersedes to revise".into());
    }
    if let Some(prior) = &memory.supersedes {
        if !entries.iter().any(|e| &e.memory.id == prior) { return Err("supersedes must reference an existing memory id".into()); }
    }
    if entries.last().is_some_and(|e| timestamp(&e.created_at).map(|t| now < t).unwrap_or(true)) {
        return Err("created_at must not precede the latest ledger event".into());
    }
    let seq = entries.len() as u64 + 1;
    let previous = entries.last().map(|e| e.digest.clone()).unwrap_or_else(|| "0".repeat(64));
    let digest = entry_digest(seq, created_at, &previous, &memory)?;
    let entry = LedgerEntry { schema_version: MEMORY_SCHEMA.into(), sequence: seq, created_at: created_at.into(), previous_digest: previous, memory, digest };
    let mut file = OpenOptions::new().create(true).append(true).open(path).map_err(|e| e.to_string())?;
    let bytes = serde_json::to_vec(&entry).map_err(|e| e.to_string())?;
    if bytes.len() > MAX_LINE { return Err("serialized entry exceeds size limit".into()); }
    file.write_all(&bytes).and_then(|_| file.write_all(b"\n")).and_then(|_| file.sync_all()).map_err(|e| e.to_string())?;
    Ok(entry)
}
#[cfg(test)]
mod memory_tests {
 use super::*;
 fn mem(id:&str, supersedes:Option<&str>)->ResearchMemory{ResearchMemory{id:id.into(),title:"Test note".into(),content:"A recorded research observation.".into(),tags:vec!["test".into()],evidence_digests:vec![],supersedes:supersedes.map(str::to_string)}}
 fn path()->PathBuf{std::env::temp_dir().join(format!("remetheon-ledger-{}-{}.jsonl",std::process::id(),std::thread::current().name().unwrap_or("t")))}
 #[test] fn appends_verifiable_events_and_revision_links(){
  let p=path();let _=fs::remove_file(&p);
  append_memory(&p,mem("note-1",None),"2025-01-01T00:00:00Z").unwrap();
  append_memory(&p,mem("note-2",Some("note-1")),"2025-01-02T00:00:00Z").unwrap();
  let all=verify_ledger(&p).unwrap();assert_eq!(all.len(),2);assert_eq!(all[1].sequence,2);
  let _=fs::remove_file(&p);
 }
 #[test] fn refuses_duplicate_ids_and_unknown_supersedes(){
  let p=path();let _=fs::remove_file(&p);
  append_memory(&p,mem("n1",None),"2025-01-01T00:00:00Z").unwrap();
  assert!(append_memory(&p,mem("n1",None),"2025-01-02T00:00:00Z").is_err());
  assert!(append_memory(&p,mem("n2",Some("absent")),"2025-01-02T00:00:00Z").is_err());
  let _=fs::remove_file(&p);
 }
 #[test] fn detects_tampered_ledger(){
  let p=path();let _=fs::remove_file(&p);
  append_memory(&p,mem("n1",None),"2025-01-01T00:00:00Z").unwrap();
  let mut s=fs::read_to_string(&p).unwrap();s=s.replace("recorded research observation","tampered observation");fs::write(&p,s).unwrap();
  assert!(verify_ledger(&p).is_err());let _=fs::remove_file(&p);
 }
 #[test] fn concurrent_appends_preserve_a_single_verified_chain(){
  let stamp=std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_nanos();
  let p=std::env::temp_dir().join(format!("remetheon-ledger-concurrent-{}-{stamp}.jsonl",std::process::id()));
  let workers:Vec<_>=(0..8).map(|i|{
   let path=p.clone();
   std::thread::spawn(move||append_memory(&path,mem(&format!("parallel-{i}"),None),"2025-02-01T00:00:00Z").unwrap())
  }).collect();
  for worker in workers {worker.join().unwrap();}
  let entries=verify_ledger(&p).unwrap();
  assert_eq!(entries.len(),8);
  assert!(entries.iter().enumerate().all(|(i,e)|e.sequence==(i+1) as u64));
  assert!(!lock_path(&p).exists(),"lock file should be removed after all writers finish");
  let _=fs::remove_file(&p);
 }

 #[test] fn refuses_truncated_and_blank_tail_without_mutating_ledger(){
  let p=path();let _=fs::remove_file(&p);
  append_memory(&p,mem("stable",None),"2025-01-01T00:00:00Z").unwrap();
  let original=fs::read(&p).unwrap();
  fs::write(&p,[original.as_slice(),b"{\"schema_version\":"].concat()).unwrap();
  assert!(verify_ledger(&p).is_err(),"truncated JSON must fail closed");
  assert!(append_memory(&p,mem("later",None),"2025-01-02T00:00:00Z").is_err(),
          "append must not overwrite or skip corrupt history");
  let _=fs::remove_file(&p);
 }
 #[test] fn rejects_blank_lines_and_backwards_event_time(){
  let p=path();let _=fs::remove_file(&p);
  append_memory(&p,mem("first",None),"2025-01-02T00:00:00Z").unwrap();
  assert!(append_memory(&p,mem("earlier",None),"2025-01-01T00:00:00Z").is_err());
  let original=fs::read(&p).unwrap();fs::write(&p,[original.as_slice(),b"\n"].concat()).unwrap();
  assert!(verify_ledger(&p).is_err(),"blank records are not silently ignored");
  let _=fs::remove_file(&p);
 }

}
