# The shared scenario

Every example runs the same task so the eight files can be compared line for line.

Prompt given to the agent (SIGNER_NAME and SIGNER_EMAIL come from the environment):

> Find the template named "Template_Test_NDA". Send it to SIGNER_NAME at SIGNER_EMAIL with the title "Agent example". Then read the document back and confirm the signer email on it matches SIGNER_EMAIL. Report the document ID and the signer email. Finally revoke the document with the message "Example run, revoked" and confirm it is revoked.

Expected tool calls, in order:

1. `list_templates` to find the template ID
2. `send_document_from_template` with one role (roleIndex 1, the signer's name and email)
3. `get_document_properties` with the new document ID
4. `revoke_document` with the same ID
5. Possibly `get_document_properties` again to confirm the revoke

Why the read-back step is in the prompt: during sandbox verification the API accepted a malformed send with 201 and sent the document to the template's default signer. A 2xx on a send is not proof of who received it. Every example therefore reads the document back before reporting success, and the guardrails page says the same.

Environment variables every example reads:

| Variable | Meaning |
|---|---|
| `BOLDSIGN_REGION` | US, EU, CA or AU for the REST base URL. Default US. The MCP server has one URL, https://mcp.boldsign.com/mcp, for every region. |
| `BOLDSIGN_API_KEY` | Sandbox API key. Leave unset in a Claude Code cloud session where a network secret attaches it. |
| `SIGNER_NAME`, `SIGNER_EMAIL` | The person who receives the test document. Use your own address. |
| `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` | For the model. In a cloud session these are network secrets too. |
