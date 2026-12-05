use remetheon::efo::{evaluate_test, export_chain, record, register_test, verify_chain, verify_export};
use serde_json::json;

fn fixture() -> (remetheon::efo::EfoRecord, remetheon::efo::EfoRecord,
                 remetheon::efo::FalsificationTest, remetheon::efo::TestOutcome) {
    let observation = record(
        "observation", "2025-01-01T00:00:00Z", "2025-01-01T00:00:00Z",
        "fixture", "baseline", json!({"score": 1}), vec![],
    ).unwrap();
    let hypothesis = record(
        "hypothesis", "2025-01-02T00:00:00Z", "2025-01-02T00:00:00Z",
        "fixture", "score is greater than 3", json!({"prediction": 4}),
        vec![observation.digest().unwrap()],
    ).unwrap();
    let test = register_test(&hypothesis, "score", "gt", 3.0,
        "2025-01-03T00:00:00Z", "2025-01-05T00:00:00Z").unwrap();
    let outcome = evaluate_test(&test, "score", "2025-01-05T00:00:00Z",
        "2025-01-05T00:01:00Z", "fixture", Some(4.0)).unwrap();
    (observation, hypothesis, test, outcome)
}

#[test]
fn valid_efo_lineage_and_export_round_trip() {
    let (observation, hypothesis, test, outcome) = fixture();
    let records = vec![observation, hypothesis];
    let tests = vec![test];
    let outcomes = vec![outcome];
    assert!(verify_chain(&records, &tests, &outcomes));
    let export = export_chain(&records, &tests, &outcomes).unwrap();
    assert!(verify_export(&export));
}

#[test]
fn chain_rejects_verdict_tampering_and_forward_evidence() {
    let (observation, hypothesis, test, mut outcome) = fixture();
    outcome.verdict = "falsified".into();
    assert!(!verify_chain(&[observation.clone(), hypothesis.clone()], &[test.clone()], &[outcome]));

    // The referenced record exists and is valid, but was recorded after its dependent.
    let early = record(
        "observation", "2025-01-01T00:00:00Z", "2025-01-01T00:00:00Z",
        "fixture", "early", json!({}), vec![],
    ).unwrap();
    let late = record(
        "observation", "2025-01-02T00:00:00Z", "2025-01-02T00:00:00Z",
        "fixture", "late", json!({}), vec![],
    ).unwrap();
    let dependent = record(
        "hypothesis", "2025-01-01T12:00:00Z", "2025-01-01T12:00:00Z",
        "fixture", "depends on future", json!({}), vec![late.digest().unwrap()],
    ).unwrap();
    assert!(!verify_chain(&[early, late, dependent], &[], &[]));
}

#[test]
fn export_digest_and_invalid_evidence_are_fail_closed() {
    let (observation, hypothesis, test, outcome) = fixture();
    let records = vec![observation, hypothesis];
    let tests = vec![test];
    let outcomes = vec![outcome];
    let mut export = export_chain(&records, &tests, &outcomes).unwrap();
    export.payload["outcomes"][0]["verdict"] = json!("falsified");
    assert!(!verify_export(&export));

    let (observation, hypothesis, test, outcome) = fixture();
    let duplicated = record(
        "hypothesis", "2025-01-02T00:00:00Z", "2025-01-02T00:00:00Z",
        "fixture", "duplicate evidence", json!({}),
        vec![observation.digest().unwrap(), observation.digest().unwrap()],
    );
    assert!(duplicated.is_err());
    assert!(verify_chain(&[observation, hypothesis], &[test], &[outcome]));
}
