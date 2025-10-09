

| category       | method   | endpoint                           | description                                                                     | availability   |
|:---------------|:---------|:-----------------------------------|:--------------------------------------------------------------------------------|:---------------|
| Workflows      | GET      | /api/v1/workflows                  | List all workflows - supports pagination, filtering by active status, tags      | All            |
| Workflows      | GET      | /api/v1/workflows/{id}             | Get a specific workflow by ID with full configuration details                   | All            |
| Workflows      | POST     | /api/v1/workflows                  | Create a new workflow with nodes, connections, and settings                     | All            |
| Workflows      | PUT      | /api/v1/workflows/{id}             | Update an existing workflow (full replacement)                                  | All            |
| Workflows      | PATCH    | /api/v1/workflows/{id}             | Partially update a workflow (specific fields only)                              | All            |
| Workflows      | DELETE   | /api/v1/workflows/{id}             | Delete a workflow permanently                                                   | All            |
| Workflows      | POST     | /api/v1/workflows/{id}/activate    | Activate or deactivate a workflow (toggle active status)                        | All            |
| Executions     | GET      | /api/v1/executions                 | List workflow executions - filter by workflowId, status, includeData parameters | All            |
| Executions     | GET      | /api/v1/executions/{id}            | Get detailed execution data including input/output for each node                | All            |
| Executions     | POST     | /api/v1/executions                 | Trigger/execute a workflow manually with optional input data                    | All            |
| Executions     | DELETE   | /api/v1/executions/{id}            | Delete an execution record permanently                                          | All            |
| Executions     | POST     | /api/v1/executions/{id}/retry      | Retry a failed execution from the point of failure                              | All            |
| Executions     | POST     | /api/v1/executions/{id}/stop       | Stop a currently running execution                                              | All            |
| Credentials    | GET      | /api/v1/credentials                | List all credentials (sensitive data is not returned)                           | All            |
| Credentials    | GET      | /api/v1/credentials/{id}           | Get a specific credential by ID (data encrypted)                                | All            |
| Credentials    | POST     | /api/v1/credentials                | Create a new credential with encrypted data                                     | All            |
| Credentials    | PUT      | /api/v1/credentials/{id}           | Update an existing credential (full replacement)                                | All            |
| Credentials    | PATCH    | /api/v1/credentials/{id}           | Partially update a credential (specific fields)                                 | All            |
| Credentials    | DELETE   | /api/v1/credentials/{id}           | Delete a credential permanently                                                 | All            |
| Credentials    | POST     | /api/v1/credentials/{id}/test      | Test credential connection to verify it works                                   | All            |
| Tags           | GET      | /api/v1/tags                       | List all tags used in the instance                                              | All            |
| Tags           | GET      | /api/v1/tags/{id}                  | Get a specific tag by ID                                                        | All            |
| Tags           | POST     | /api/v1/tags                       | Create a new tag                                                                | All            |
| Tags           | PUT      | /api/v1/tags/{id}                  | Update an existing tag name                                                     | All            |
| Tags           | DELETE   | /api/v1/tags/{id}                  | Delete a tag (removes from all associated resources)                            | All            |
| Users          | GET      | /api/v1/users                      | List all users in the instance                                                  | All            |
| Users          | GET      | /api/v1/users/{id}                 | Get a specific user's information by ID                                         | All            |
| Variables      | GET      | /api/v1/variables                  | List all environment variables                                                  | All            |
| Variables      | GET      | /api/v1/variables/{id}             | Get a specific variable by ID or key                                            | All            |
| Variables      | POST     | /api/v1/variables                  | Create a new environment variable                                               | All            |
| Variables      | DELETE   | /api/v1/variables/{id}             | Delete an environment variable                                                  | All            |
| Audit          | POST     | /api/v1/audit                      | Generate security audit report (enterprise feature)                             | Enterprise     |
| Source Control | GET      | /api/v1/source-control/preferences | Get source control connection preferences and status                            | Enterprise     |
| Source Control | POST     | /api/v1/source-control/pull        | Pull changes from connected Git repository                                      | Enterprise     |
| Source Control | POST     | /api/v1/source-control/push        | Push local changes to connected Git repository                                  | Enterprise     |
| Source Control | GET      | /api/v1/source-control/get-status  | Get current Git status (modified, new, deleted files)                           | Enterprise     |
| Source Control | POST     | /api/v1/source-control/disconnect  | Disconnect from Git repository                                                  | Enterprise     |
| Projects       | GET      | /api/v1/projects                   | List all projects in the instance                                               | Enterprise     |
| Projects       | GET      | /api/v1/projects/{id}              | Get a specific project by ID with members and resources                         | Enterprise     |
| Projects       | POST     | /api/v1/projects                   | Create a new project                                                            | Enterprise     |
| Projects       | PUT      | /api/v1/projects/{id}              | Update project details                                                          | Enterprise     |
| Projects       | DELETE   | /api/v1/projects/{id}              | Delete a project                                                                | Enterprise     |

## Key Implementation Notes

### Authentication
All requests require `X-N8N-API-KEY` header:[6][7]
```javascript
headers: {
  'X-N8N-API-KEY': 'your_api_key_here',
  'Content-Type': 'application/json'
}
```

### Base URL
All endpoints use base: `https://your-n8n-instance.com`[4]

### Query Parameters
**Workflows**:[4]
- `?active=true/false` - Filter by active status
- `?tags=tagName` - Filter by tag
- `?limit=50` - Pagination limit
- `?cursor=abc123` - Pagination cursor

**Executions**:[4]
- `?workflowId={id}` - Filter by workflow
- `?status=success|error|waiting` - Filter by status
- `?includeData=true` - Include full execution data

### Response Format
All responses return JSON with standard structure[5][4]

### Rate Limits
Community edition has no documented rate limits, but excessive requests may impact performance[8]
