# n8n Response Format Guide

This document explains how to format your n8n webhook responses to create rich Discord messages with embeds, buttons, files, and more.

## Table of Contents
- [Simple Text Response](#simple-text-response)
- [Rich Embed Response](#rich-embed-response)
- [File Attachment Response](#file-attachment-response)
- [Multiple Messages](#multiple-messages)
- [Async Job Responses](#async-job-responses)

---

## Simple Text Response

The simplest response is plain text or a JSON object with a `response` field.

### Plain Text
```
Hello from n8n!
```

### JSON with Response Field
```json
{
  "response": "Your request was processed successfully!"
}
```

---

## Rich Embed Response

Create beautiful, structured messages with Discord embeds.

### Basic Embed
```json
{
  "embed": {
    "title": "Weather Report",
    "description": "Current weather conditions",
    "color": 3447003
  }
}
```

### Full Embed with All Features
```json
{
  "embed": {
    "title": "Server Status Report",
    "description": "All systems operational",
    "color": 3066993,
    "fields": [
      {
        "name": "CPU Usage",
        "value": "45%",
        "inline": true
      },
      {
        "name": "Memory",
        "value": "2.1 GB / 8 GB",
        "inline": true
      },
      {
        "name": "Uptime",
        "value": "7 days, 3 hours",
        "inline": false
      }
    ],
    "thumbnail": "https://example.com/icon.png",
    "image": "https://example.com/chart.png",
    "footer": "Last updated",
    "timestamp": "2025-01-07T10:30:00Z",
    "author": {
      "name": "System Monitor",
      "icon_url": "https://example.com/author-icon.png",
      "url": "https://example.com/dashboard"
    }
  }
}
```

### Color Reference
Colors can be specified as integers or hex strings:
- **Green (Success)**: `3066993` or `"#2ECC71"`
- **Red (Error)**: `15158332` or `"#E74C3C"`
- **Blue (Info)**: `3447003` or `"#3498DB"`
- **Yellow (Warning)**: `16776960` or `"#FFFF00"`
- **Purple**: `10181046` or `"#9B59B6"`

### Field Properties
- `name`: Field title (required)
- `value`: Field content (required)
- `inline`: `true` for side-by-side fields, `false` for full-width (optional, default: `false`)

---

## File Attachment Response

Send files from your n8n workflow directly to Discord.

```json
{
  "file": {
    "url": "https://example.com/reports/monthly-report.pdf",
    "filename": "monthly-report.pdf",
    "description": "Here's your monthly report!"
  }
}
```

### Properties
- `url`: Direct URL to the file (required)
- `filename`: Display name for the file (optional)
- `description`: Text message to accompany the file (optional)

---

## Multiple Messages

Send multiple messages in sequence (embeds, text, files).

```json
{
  "messages": [
    {
      "response": "Processing your request..."
    },
    {
      "embed": {
        "title": "Results",
        "description": "Here are your results:",
        "color": 3066993,
        "fields": [
          {"name": "Total", "value": "42", "inline": true},
          {"name": "Status", "value": "Complete", "inline": true}
        ]
      }
    },
    {
      "file": {
        "url": "https://example.com/results.csv",
        "filename": "results.csv",
        "description": "Download full results"
      }
    }
  ]
}
```

---

## Async Job Responses

For long-running tasks, return a job ID immediately and update later.

### Initial Response (Immediate)
When the command is first executed, n8n should return a job ID:

```json
{
  "job_id": "abc123xyz",
  "status": "started",
  "estimated_time": "5 minutes"
}
```

The bot will:
1. Show a "Job started" message with the job ID
2. Automatically monitor the job status
3. Notify the user when complete

### Job Status Endpoint
Create an endpoint `job-status/{job_id}` that returns:

**While Running:**
```json
{
  "status": "running",
  "progress": "Processing item 5 of 10"
}
```

**When Complete:**
```json
{
  "status": "completed",
  "result": {
    "embed": {
      "title": "Job Completed",
      "description": "Your data processing is complete!",
      "color": 3066993,
      "fields": [
        {"name": "Items Processed", "value": "10", "inline": true},
        {"name": "Duration", "value": "4m 32s", "inline": true}
      ]
    }
  }
}
```

**When Failed:**
```json
{
  "status": "failed",
  "error": "Database connection timeout"
}
```

---

## n8n Implementation Examples

### Example 1: Simple Text Response
In n8n, use a **Set** node or **Function** node:

```javascript
return {
  json: {
    response: "Hello from n8n! Your data was processed."
  }
};
```

### Example 2: Dynamic Embed with Data
```javascript
const data = $input.item.json;

return {
  json: {
    embed: {
      title: `User Profile: ${data.username}`,
      description: data.bio,
      color: 3447003,
      fields: [
        {
          name: "Join Date",
          value: data.joinDate,
          inline: true
        },
        {
          name: "Posts",
          value: data.postCount.toString(),
          inline: true
        }
      ],
      thumbnail: data.avatarUrl,
      footer: "Profile data from API"
    }
  }
};
```

### Example 3: Conditional Response
```javascript
const status = $input.item.json.status;

if (status === "success") {
  return {
    json: {
      embed: {
        title: "✅ Success",
        description: "Operation completed successfully!",
        color: 3066993
      }
    }
  };
} else {
  return {
    json: {
      embed: {
        title: "❌ Failed",
        description: "Operation failed. Please try again.",
        color: 15158332
      }
    }
  };
}
```

### Example 4: File Generation and Response
1. **Generate File** (e.g., CSV, PDF) in n8n
2. **Upload to Storage** (S3, Google Drive, etc.)
3. **Return File Response**:

```javascript
return {
  json: {
    file: {
      url: $node["Upload File"].json.url,
      filename: "report.csv",
      description: "Your custom report is ready!"
    }
  }
};
```

### Example 5: Async Job Pattern
**Workflow 1 - Start Job:**
```javascript
const jobId = $node["Generate ID"].json.id;

// Store job in database as "running"
// Start long-running process in background

return {
  json: {
    job_id: jobId,
    status: "started"
  }
};
```

**Workflow 2 - Status Check Webhook:**
```javascript
const jobId = $request.params.jobId;
const jobData = $node["Get Job"].json;

if (jobData.status === "completed") {
  return {
    json: {
      status: "completed",
      result: {
        embed: {
          title: "Job Complete!",
          description: jobData.resultMessage,
          color: 3066993
        }
      }
    }
  };
}

return {
  json: {
    status: jobData.status,
    progress: jobData.progress
  }
};
```

---

## Best Practices

1. **Always Include Context**: Include command name and user info in embeds when relevant
2. **Use Colors Meaningfully**: Green for success, red for errors, blue for info
3. **Keep Descriptions Concise**: Discord truncates long text
4. **Test Responses**: Use n8n's test webhook feature to verify formatting
5. **Handle Errors Gracefully**: Return helpful error messages in embed format
6. **Use Inline Fields Wisely**: 2-3 inline fields per row looks best
7. **Image Sizes**: Thumbnails (small icon) vs images (full-width display)
8. **Timestamps**: Use ISO 8601 format for automatic Discord timestamp rendering

---

## Error Handling

If your n8n workflow encounters an error, return a structured error response:

```json
{
  "embed": {
    "title": "❌ Error Occurred",
    "description": "Failed to process your request",
    "color": 15158332,
    "fields": [
      {
        "name": "Error Type",
        "value": "DatabaseConnectionError"
      },
      {
        "name": "Details",
        "value": "Unable to connect to the database. Please try again later."
      }
    ],
    "footer": "If this persists, contact support"
  }
}
```

---

## Testing Your Responses

1. **n8n Webhook Test**: Use the "Test URL" feature in n8n webhook nodes
2. **Discord Bot Testing**: Create a test Discord server for development
3. **Validate JSON**: Use tools like JSONLint to validate your response structure
4. **Check Colors**: Preview color codes at [Discord Color Picker](https://discordjs.guide/popular-topics/embeds.html#embed-preview)

---

## Resources

- [Discord Embed Structure](https://discord.com/developers/docs/resources/channel#embed-object)
- [Discord.py Embed Documentation](https://discordpy.readthedocs.io/en/stable/api.html#discord.Embed)
- [n8n Webhook Node](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook/)
