# Assistant knowledge documents

The assistant does not ship with agricultural facts that have not been checked
against a primary source. The knowledge base starts empty intentionally. With
the default configuration, add reviewed JSON Lines records to
`backend/knowledge/documents.jsonl`, then restart the backend to load them.

Each non-empty line must be a JSON object with:

- `source_key`: stable unique key for future updates
- `title`, `content`
- `topic`, `language`
- `publisher`, `source_url`
- `verified`: set to `true` only after a person reviews the source and excerpt
- Optional `crop`, `publication_info`

Prefer ICAR, State Agricultural University, Krishi Vigyan Kendra, or government
publications. Preserve publication details and source links. Do not include
farmer names, phone numbers, uploaded audio, or other personal data. Documents
marked `verified: false` are retained as metadata but never retrieved for answers.

Example shape (replace the placeholder with reviewed source material before use):

```json
{"source_key":"icar-example-2025","title":"Reviewed publication title","content":"Reviewed excerpt from the publication.","crop":"Rice","topic":"irrigation","language":"en-IN","publisher":"ICAR","publication_info":"2025 edition","source_url":"https://icar.org.in/","verified":false}
```
