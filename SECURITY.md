# Security Policy - Discord n8n Bot

## Reporting Security Vulnerabilities

If you discover a security vulnerability in this project, please email security@example.com with:
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)

**Please do not open public issues for security vulnerabilities.**

## Security Practices

### 1. Dependency Management

We maintain security through:

- **Pinned Versions**: All dependencies use exact version pins (`==`) to ensure reproducible, audited builds
- **Regular Audits**: Automated security scans run on every build
- **Minimal Dependencies**: Only required packages are included; unused dependencies are removed
- **Lockfiles**: Using pip-tools for guaranteed dependency resolution

### 2. Automated Security Scanning

All pushes are checked with:

- **pip-audit**: Detects known vulnerabilities in dependencies
- **safety**: Additional vulnerability scanning
- **bandit**: Static analysis for code security issues

Run locally with:
```bash
make audit
```

### 3. Input Validation

- All user inputs are validated through `bot/validators.py`
- Command names, parameters, and URLs are sanitized
- SSRF protection prevents access to private IP ranges
- File uploads are restricted and sanitized

### 4. Authentication & Authorization

- Admin commands require verified Discord roles/IDs
- Bot owner verification for sensitive operations
- Rate limiting prevents brute force attacks
- Audit logging tracks all admin actions

### 5. Secret Management

- No secrets stored in code
- Environment variables loaded from `.env` (not in repo)
- Sensitive data not logged or exposed in errors
- Configuration validation on startup

### 6. Docker Security

- Non-root user execution
- Minimal base image (python:3.11-slim)
- Health checks configured
- No unnecessary system packages

## Version Support

- **Python**: 3.11+ (as per project requirements)
- **discord.py**: 2.6.4+ (pinned)
- **Dependent libraries**: See requirements.txt

## Security Update Process

1. **Vulnerability Discovered**: Report via security@example.com
2. **Assessment**: Security team evaluates impact and severity
3. **Patching**: Fix developed and tested
4. **Release**: Security patch released with CVE notification if applicable
5. **Communication**: Users notified of available updates

## Dependency Security Policy

### Automatic Scanning

- **On every build**: pip-audit, safety, and bandit run automatically
- **On every PR**: Checks must pass before merge
- **On releases**: Full security audit before publishing

### Manual Review

- Dependencies reviewed for:
  - Known vulnerabilities
  - Active maintenance
  - Code quality
  - License compatibility (MIT/Apache preferred)

### Deprecation Policy

When a dependency becomes vulnerable:
1. **Immediate**: Version constraint updated or dependency removed
2. **Short-term**: Search for alternatives if needed
3. **Communication**: Release notes document the change

## Code Security Review

### Before Each Release

- [ ] All security audits pass
- [ ] No critical/high severity issues
- [ ] Input validation comprehensive
- [ ] Error handling doesn't leak sensitive data
- [ ] Authentication checks in place
- [ ] Rate limiting active
- [ ] Logs don't contain secrets

### Areas of Focus

1. **Input Validation** - Command names, parameters, URLs
2. **SSRF Prevention** - No access to internal networks
3. **Rate Limiting** - Protection against abuse
4. **Error Handling** - No information disclosure
5. **Logging** - No secrets in logs
6. **Dependencies** - All pinned, audited versions

## Known Security Considerations

### Design Decisions

1. **Pinned Dependencies**: Intentional for reproducibility and security
2. **Non-root Docker**: Reduces container escape impact
3. **Input Validation**: Strict to prevent injection attacks
4. **SSRF Protection**: Blocks private IP ranges by default

### Configuration

- `ALLOW_LOCAL_WEBHOOKS`: Only set to `true` in development
- `ADMIN_ROLE_IDS`: Restrict to trusted roles
- `BOT_OWNER_ID`: Specific user with full access

## Security Checklist

For contributors adding new features:

- [ ] User inputs are validated
- [ ] No secrets in code or logs
- [ ] Dependencies are pinned
- [ ] Error messages don't leak sensitive info
- [ ] Rate limiting considered
- [ ] Authentication checked
- [ ] Tests include security cases
- [ ] Audit passes: `make audit`

## Monitoring & Incident Response

### Logs to Monitor

- Authentication failures
- Rate limit violations
- Validation errors
- Webhook failures

### Incident Response

If a security issue is discovered in production:

1. **Immediate**: Stop affected functionality if critical
2. **Investigate**: Determine scope and impact
3. **Patch**: Deploy fix
4. **Review**: Post-incident analysis
5. **Update**: Documentation and policy adjustments

## Additional Resources

- OWASP Top 10: https://owasp.org/www-project-top-ten/
- CWE Top 25: https://cwe.mitre.org/top25/
- Python Security: https://python-security.readthedocs.io/

## Contact

- **Security Issues**: security@example.com
- **General Questions**: Use GitHub Issues or Discussions
- **Urgent**: Contact maintainers directly

---

Last Updated: 2024
