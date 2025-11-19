# QA Report Template - Discord n8n Bot

This template should be used for release QA documentation to ensure comprehensive testing and security validation.

## Release Information

- **Version**: [e.g., 1.0.0]
- **Release Date**: [YYYY-MM-DD]
- **Release Manager**: [Name]
- **QA Tester**: [Name]

## 1. Dependency Audit Results

### 1.1 Dependency Summary

- **Total Production Dependencies**: [Number]
- **Total Development Dependencies**: [Number]
- **Audit Tool Versions**:
  - pip-audit: [version]
  - safety: [version]
  - bandit: [version]

### 1.2 Vulnerability Scan Results

```bash
# Run these commands and include output
$ make audit
```

- **pip-audit Result**: ✓ PASS / ⚠️ WARNINGS / ❌ FAIL
  - Critical Issues: [Number]
  - High Severity: [Number]
  - Medium Severity: [Number]
  - Low Severity: [Number]

- **Safety Result**: ✓ PASS / ⚠️ WARNINGS / ❌ FAIL
  - Issues Found: [Number]
  - Documented Exceptions: [List any]

- **Bandit Result**: ✓ PASS / ⚠️ WARNINGS / ❌ FAIL
  - High Severity: [Number]
  - Medium Severity: [Number]
  - Low Severity: [Number]
  - Notes: [Any findings requiring attention]

### 1.3 Dependency Changes Since Last Release

- **Added Dependencies**:
  - [Package name==version] - [Reason]

- **Updated Dependencies**:
  - [Package name: old_version → new_version] - [Reason]

- **Removed Dependencies**:
  - [Package name] - [Reason]

## 2. Functional Testing

### 2.1 Core Bot Functionality

- [ ] Bot starts successfully
- [ ] Bot connects to Discord
- [ ] Admin commands work (add/remove/list custom commands)
- [ ] Custom commands execute properly
- [ ] Webhook integration works
- [ ] Rate limiting functions correctly
- [ ] Audit logging works

### 2.2 Test Coverage

```bash
$ make test
```

- **Code Coverage**: [%]
- **Tests Passed**: [Number]/[Total]
- **Tests Failed**: [Number]
- **Skipped**: [Number]

### 2.3 Security Testing

- [ ] SSRF protection working (private IPs blocked)
- [ ] Input validation preventing injection
- [ ] Authentication properly enforced
- [ ] Error handling doesn't leak sensitive info
- [ ] Rate limiting prevents abuse

## 3. Docker Build Testing

### 3.1 Production Image

```bash
$ make docker-build
```

- [ ] Build completed successfully
- [ ] Image size: [MB]
- [ ] Contains pinned dependencies
- [ ] Non-root user enforced
- [ ] Health check configured

### 3.2 Development Image

```bash
$ make docker-dev
```

- [ ] Build completed successfully
- [ ] Development tools available
- [ ] Hot reloading works
- [ ] All dev dependencies installed

### 3.3 Test Image

```bash
docker build -f Dockerfile.test -t discord-n8n-bot:test .
docker run discord-n8n-bot:test
```

- [ ] Build completed successfully
- [ ] Tests run in container
- [ ] Coverage reports generated

## 4. Code Quality Checks

```bash
$ make lint      # flake8
$ make type-check # mypy
$ make format     # black, isort
```

- [ ] Linting: ✓ PASS
- [ ] Type Checking: ✓ PASS
- [ ] Code Formatting: ✓ PASS
- [ ] Import Sorting: ✓ PASS

## 5. Documentation Review

- [ ] CONTRIBUTING.md updated with dependency policy
- [ ] Dependency management section complete
- [ ] Audit instructions clear
- [ ] README reflects any system dependency changes
- [ ] Changelog updated

## 6. Installation & Deployment Testing

### 6.1 Fresh Installation

```bash
# Create clean venv
python3 -m venv test_venv
source test_venv/bin/activate

# Install from requirements
pip install -r requirements.txt
```

- [ ] Installation completed without errors
- [ ] All dependencies resolved
- [ ] No version conflicts
- [ ] Bot runs successfully

### 6.2 Docker Deployment

- [ ] Docker compose up succeeds
- [ ] All services start correctly
- [ ] Logs show no errors
- [ ] Health checks pass

## 7. Known Issues & Mitigations

- [ ] No critical known issues
- [ ] Any warnings documented: [List]
- [ ] Mitigations in place: [Describe]

## 8. Sign-Off

- [ ] Release Candidate Approved by QA
- [ ] Security Review Passed
- [ ] Performance Acceptable
- [ ] Documentation Complete

**QA Sign-Off**: _________________ Date: _________

**Security Review**: _________________ Date: _________

**Release Manager**: _________________ Date: _________

---

## Appendix: Useful Commands

### Running Audits

```bash
# Full security audit
make audit

# Individual tools
pip-audit --desc
safety check
bandit -r bot cogs -ll

# Tests with coverage
make test

# Code quality
make lint
make type-check
make format
```

### Updating Dependencies

```bash
# Edit requirements.in
# Then regenerate
pip-compile requirements.in

# Install new dependencies
pip install -r requirements.txt

# Run audit
make audit
```

### Docker Commands

```bash
# Production build
docker build -t discord-n8n-bot:latest .

# Development build
docker build -f Dockerfile.dev -t discord-n8n-bot:dev .

# Test build
docker build -f Dockerfile.test -t discord-n8n-bot:test .

# Run production
docker run --env-file .env discord-n8n-bot:latest

# Docker compose
docker-compose up -d
```
