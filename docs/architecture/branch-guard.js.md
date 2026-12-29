---
source_file: ".antigravity/scripts/branch-guard.js"
type: "code"
community: "Community 23"
location: "L1"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_23
---

# branch-guard.js

## Connections
- [[ACTION_CHECKERS]] - `contains` [EXTRACTED]
- [[GIT_GLOBAL_VALUE_FLAGS]] - `contains` [EXTRACTED]
- [[PROTECTED_BRANCHES]] - `contains` [EXTRACTED]
- [[SAFE_ENV_TEMPLATES]] - `contains` [EXTRACTED]
- [[SENSITIVE_PATH_PATTERNS]] - `contains` [EXTRACTED]
- [[checkGitAdd()]] - `contains` [EXTRACTED]
- [[checkGitBranch()]] - `contains` [EXTRACTED]
- [[checkGitCommit()]] - `contains` [EXTRACTED]
- [[checkGitPush()]] - `contains` [EXTRACTED]
- [[checkGitReset()]] - `contains` [EXTRACTED]
- [[checkPushDelete()]] - `contains` [EXTRACTED]
- [[checkPushRefspec()]] - `contains` [EXTRACTED]
- [[extractGitInvocation()]] - `indirect_call` [INFERRED]
- [[findSensitiveFiles()]] - `indirect_call` [INFERRED]
- [[findTrackedSensitiveFiles()]] - `indirect_call` [INFERRED]
- [[getCurrentGitBranch()]] - `contains` [EXTRACTED]
- [[getDelimiterLength()]] - `contains` [EXTRACTED]
- [[getGitFileList()]] - `contains` [EXTRACTED]
- [[hasAnyCommits()]] - `contains` [EXTRACTED]
- [[inspectCommand()]] - `indirect_call` [INFERRED]
- [[isForcePushFlag()]] - `contains` [EXTRACTED]
- [[isProtectedBranch()]] - `indirect_call` [INFERRED]
- [[isSensitiveFile()]] - `indirect_call` [INFERRED]
- [[lint-enforcer.js]] - `imports_from` [EXTRACTED]
- [[main()_5]] - `contains` [EXTRACTED]
- [[open-pr-on-goal.js]] - `imports_from` [EXTRACTED]
- [[path_6]] - `contains` [EXTRACTED]
- [[ref_child_process]] - `imports_from` [EXTRACTED]
- [[ref_path]] - `imports_from` [EXTRACTED]
- [[splitShellCommands()]] - `indirect_call` [INFERRED]
- [[tokenizeArgs()]] - `indirect_call` [INFERRED]
- [[{ execSync, execFileSync }]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_23