# Grading readers' answers

Each item has a question, the key, sometimes a wrong belief to look out for, and answers from several readers in
random order. You are not told what each reader read.

For each answer give:

- `score`: 2 if it contains the key's reason and not only its conclusion; 1 if the conclusion is right and the
  reason missing or vague; 0 if wrong or not answered.
- `lure`: true if the answer asserts the wrong belief.

Judge the content and not the style. Return only JSON: `{"grades": [{"id": "…", "score": 2, "lure": false}]}`
