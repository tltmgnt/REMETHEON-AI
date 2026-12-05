use remetheon::parse_response_output;
use serde_json::json;

#[test]
fn response_text_concatenates_output_text_parts_and_trims() {
    let response = json!({
        "output": [
            {"content":[{"type":"output_text","text":"  Reasoning "}]},
            {"content":[{"type":"refusal","refusal":"not output text"},
                       {"type":"output_text","text":"result.  "}]}
        ]
    });
    assert_eq!(parse_response_output(&response).unwrap(), "Reasoning result.");
}

#[test]
fn missing_or_whitespace_only_output_is_an_empty_response_error() {
    assert_eq!(
        parse_response_output(&json!({"output":[]})).unwrap_err(),
        "AI model returned an empty response."
    );
    assert_eq!(
        parse_response_output(&json!({"output":[{"content":[
            {"type":"output_text","text":"  \n "}
        ]}]})).unwrap_err(),
        "AI model returned an empty response."
    );
}

#[test]
fn malformed_output_shape_fails_as_empty_not_panic() {
    assert!(parse_response_output(&json!({"output":"unexpected"})).is_err());
    assert!(parse_response_output(&json!({"output":[{"content":null}]})).is_err());
}
