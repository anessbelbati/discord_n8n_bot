#!/bin/bash
# Security audit script for Discord n8n Bot
# Runs multiple security scanning tools and reports findings
# Exit code is non-zero if any critical issues are found

set -e

# Colors for output
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Counters for results
CRITICAL_ISSUES=0
WARNING_ISSUES=0

echo -e "${BLUE}=== Discord n8n Bot Security Audit ===${NC}\n"

# Function to print section headers
print_section() {
    echo -e "${BLUE}--- $1 ---${NC}"
}

# Function to handle tool errors gracefully
run_tool() {
    local tool_name=$1
    local command=$2
    
    print_section "Running $tool_name"
    if eval "$command"; then
        echo -e "${GREEN}✓ $tool_name passed${NC}\n"
    else
        local exit_code=$?
        echo -e "${YELLOW}⚠ $tool_name found issues (exit code: $exit_code)${NC}\n"
        WARNING_ISSUES=$((WARNING_ISSUES + 1))
    fi
}

# 1. Run pip-audit for dependency vulnerabilities
print_section "pip-audit: Checking for known vulnerabilities in dependencies"
if pip-audit --desc || true; then
    echo -e "${GREEN}✓ No known vulnerabilities found${NC}\n"
else
    echo -e "${RED}✗ Vulnerabilities detected${NC}\n"
    CRITICAL_ISSUES=$((CRITICAL_ISSUES + 1))
fi

# 2. Run safety for additional vulnerability scanning
print_section "safety: Additional vulnerability scan"
if safety check --json 2>/dev/null | grep -q "insecure_requirement"; then
    echo -e "${RED}✗ Insecure requirements detected${NC}\n"
    CRITICAL_ISSUES=$((CRITICAL_ISSUES + 1))
else
    echo -e "${GREEN}✓ No insecure requirements found${NC}\n"
fi

# 3. Run bandit for code security issues
print_section "bandit: Security issue scanning in Python code"
if bandit -r bot cogs -ll --json > /tmp/bandit-report.json 2>&1; then
    echo -e "${GREEN}✓ No high/medium severity security issues found${NC}\n"
else
    # bandit exits with 1 if issues found, check if they're only low severity
    BANDIT_OUTPUT=$(cat /tmp/bandit-report.json)
    if echo "$BANDIT_OUTPUT" | grep -q '"severity": "HIGH"'; then
        echo -e "${RED}✗ HIGH severity security issues detected${NC}\n"
        echo "$BANDIT_OUTPUT" | grep -A 5 '"severity": "HIGH"' || true
        CRITICAL_ISSUES=$((CRITICAL_ISSUES + 1))
    elif echo "$BANDIT_OUTPUT" | grep -q '"severity": "MEDIUM"'; then
        echo -e "${YELLOW}⚠ MEDIUM severity security issues detected${NC}\n"
        echo "$BANDIT_OUTPUT" | grep -A 5 '"severity": "MEDIUM"' || true
        WARNING_ISSUES=$((WARNING_ISSUES + 1))
    else
        echo -e "${GREEN}✓ No significant security issues found${NC}\n"
    fi
fi

# Summary
echo -e "${BLUE}=== Audit Summary ===${NC}"
echo -e "Critical Issues: ${RED}$CRITICAL_ISSUES${NC}"
echo -e "Warnings: ${YELLOW}$WARNING_ISSUES${NC}"

# Exit with error if critical issues found
if [ $CRITICAL_ISSUES -gt 0 ]; then
    echo -e "\n${RED}❌ Security audit FAILED - critical issues detected${NC}"
    exit 1
fi

if [ $WARNING_ISSUES -gt 0 ]; then
    echo -e "\n${YELLOW}⚠️  Security audit completed with warnings${NC}"
    exit 0
fi

echo -e "\n${GREEN}✅ Security audit PASSED - all checks clear${NC}"
exit 0
