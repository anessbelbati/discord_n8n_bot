# Release Checklist - Discord n8n Bot

This checklist ensures that all necessary validations and preparations are completed before deploying a new release to production.

## Pre-Release (1-2 weeks before)

### Code Quality

- [ ] All unit tests passing: `pytest tests/ -v`
- [ ] Code coverage meets minimum threshold: `pytest tests/ --cov=bot --cov-report=term-missing`
- [ ] No critical security issues in dependencies: `pip-audit` or `safety check`
- [ ] Code formatted with black: `black .`
- [ ] Code style checked with flake8: `flake8 .`
- [ ] Import order correct with isort: `isort . --check-only`
- [ ] No type errors with mypy (if enabled)

### Documentation

- [ ] README.md reflects current features and capabilities
- [ ] docs/setup-guide.md is accurate and tested
- [ ] docs/ENV_VARIABLES.md lists all environment variables with descriptions
- [ ] CHANGELOG.md is updated with new features, fixes, and breaking changes
- [ ] API/webhook documentation is current if applicable

### Dependency Management

- [ ] requirements.txt is pinned to tested versions
- [ ] No deprecated dependencies
- [ ] All security patches applied
- [ ] Test requirements (requirements-dev.txt) are up to date
- [ ] Dockerfile uses stable base images

### Configuration Validation

- [ ] .env.example is accurate and complete
- [ ] .env.dev.example works with docker-compose.dev.yml
- [ ] All documented environment variables are actually used in code
- [ ] Default values are safe for production
- [ ] Validation logic catches misconfiguration errors

## Release Candidate (1 week before)

### Integration Testing

- [ ] Full test suite passes: `pytest tests/ --verbose`
- [ ] Docker build succeeds: `docker-compose build`
- [ ] Docker image runs without errors: `docker-compose up -d`
- [ ] Bot connects to Discord successfully
- [ ] Test webhook command works: `!testwebhook`
- [ ] Create test command works: `!addcommand test <webhook_url>`
- [ ] Test command execution works
- [ ] File upload works (if enabled)
- [ ] Admin commands work correctly (with proper roles)
- [ ] Rate limiting is enforced correctly

### Configuration Testing

- [ ] Production `.env` can be generated from `.env.example`
- [ ] Development `.env.dev` can be generated from `.env.dev.example`
- [ ] All required environment variables are clearly documented
- [ ] Missing required variables produce clear error messages
- [ ] Invalid configuration values are caught and reported

### Deployment Testing

- [ ] Deploy to staging environment
- [ ] Test all major features in staging
- [ ] Verify logging is working (check logs for errors)
- [ ] Check resource usage (CPU, memory, disk) under load
- [ ] Verify backup functionality works
- [ ] Test command lifecycle: add → use → export → remove
- [ ] Verify no data loss on restart

### Security Checklist

- [ ] SSRF protection verified (localhost blocked in production)
- [ ] Input validation working for all commands
- [ ] Audit logging captures admin actions
- [ ] Rate limiting prevents abuse
- [ ] No secrets committed to repository
- [ ] .gitignore covers all sensitive files (.env, logs, data/)
- [ ] Docker image doesn't contain unnecessary dependencies

### Operational Documentation

- [ ] Operational guide is current and complete
- [ ] Troubleshooting guide covers common issues
- [ ] Backup/restore procedures documented and tested
- [ ] Health check procedures documented
- [ ] Monitoring recommendations provided
- [ ] Scaling considerations documented

## Release Day

### Final Checks

- [ ] All PR reviews completed and approved
- [ ] All integration tests pass one final time
- [ ] No uncommitted changes in repository
- [ ] Git tags are in order for versioning
- [ ] Release notes prepared and reviewed

### Deployment

- [ ] Backup current production data
- [ ] Document current version/commit hash
- [ ] Deploy new version
- [ ] Verify bot comes online in Discord
- [ ] Run smoke tests (ping, info, testwebhook)
- [ ] Monitor logs for errors
- [ ] Verify all features working in production
- [ ] Document deployment time and any issues

### Post-Release Monitoring (First 24 hours)

- [ ] Monitor error logs for issues
- [ ] Check resource usage is normal
- [ ] Verify webhook communication working
- [ ] Test admin commands work
- [ ] No increased latency or failures
- [ ] Users report no issues
- [ ] Database/data integrity verified

## Post-Release (1 week after)

### Stability Verification

- [ ] No critical issues reported
- [ ] Error rate is normal/acceptable
- [ ] Performance metrics are good
- [ ] All features stable
- [ ] Backup routine working

### Documentation Updates

- [ ] Update version references in docs
- [ ] Document any post-release patches
- [ ] Update deployment status
- [ ] Collect feedback for next iteration

## Rollback Plan

In case of critical issues:

1. **Identify Issue**: Check logs and monitoring
2. **Impact Assessment**: Determine severity and affected users
3. **Decision**: Go/No-go on rollback
4. **Execute Rollback**: 
   ```bash
   docker-compose down
   git checkout <previous-tag>
   docker-compose up -d
   ```
5. **Verification**: Test basic functionality
6. **Communication**: Notify stakeholders
7. **Post-Mortem**: Document issue and resolution

## Environment Preparation Checklist

### Production `.env` Setup

- [ ] `BOT_TOKEN` is valid production bot token
- [ ] `N8N_BASE_URL` is HTTPS and points to production n8n
- [ ] `ALLOW_LOCAL_WEBHOOKS=false` (CRITICAL)
- [ ] `LOG_LEVEL=INFO` (or appropriate level)
- [ ] `ADMIN_ROLE_IDS` configured with correct role IDs
- [ ] `BOT_OWNER_ID` set to production owner
- [ ] Rate limits set appropriately for production
- [ ] Backup settings configured
- [ ] All required fields filled in

### Infrastructure Requirements

- [ ] Server meets minimum specs (1+ CPU, 512MB+ RAM)
- [ ] Disk space adequate for logs and backups (1GB+ recommended)
- [ ] Network connectivity to Discord and n8n is stable
- [ ] Firewall rules allow bot to reach Discord and n8n
- [ ] TLS/SSL certificates valid for HTTPS endpoints
- [ ] Monitoring/alerting configured if applicable
- [ ] Backup storage accessible and verified

### Dependency Audit

- [ ] All Python dependencies reviewed
- [ ] Known vulnerabilities checked (pip-audit, safety)
- [ ] Licenses reviewed for compliance
- [ ] Deprecated libraries identified and addressed
- [ ] Version pinning appropriate for stability

## QA Sign-Off

- [ ] QA Team: All test cases passed _____________ (Date)
- [ ] DevOps: Infrastructure validated _____________ (Date)
- [ ] Security: No vulnerabilities found _____________ (Date)
- [ ] Product Owner: Feature completeness verified _____________ (Date)

## Version

- **Release Version**: ___________
- **Release Date**: ___________
- **Release Manager**: ___________
- **Previous Version**: ___________
- **Key Changes**: 
  - 
  - 

## Notes

Use this section for any additional notes or context about the release:

---

**Last Updated**: November 2024
**Checklist Version**: 1.0
