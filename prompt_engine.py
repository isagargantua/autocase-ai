"""
Prompt Engine - Builds optimized prompts for test case generation.
"""

SYSTEM_PROMPT = """You are a world-class QA Architect with 15+ years of experience in:
- Manual & Automated Testing
- BDD/TDD methodologies
- Risk-based test design
- ISTQB best practices

You generate exhaustive, professional test case suites that catch real bugs."""


def extract_columns_from_reference(ref_testcases: str) -> list:
    """Extract column names from the first header row of reference test cases."""
    for line in ref_testcases.strip().split("\n"):
        line = line.strip()
        if "|" in line and "---" not in line:
            cols = [c.strip() for c in line.split("|") if c.strip()]
            if cols:
                return cols
    return []


def build_test_case_prompt(
    user_story: str,
    tc_types: list,
    output_format: str,
    ref_story: str = "",
    ref_testcases: str = "",
    extra_instructions: str = "",
    tc_id_prefix: str = "TC",
    priority_filter: str = "All",
    tc_count: int = 20,
    use_gherkin: bool = False,
) -> str:

    has_reference = bool(ref_story.strip() and ref_testcases.strip())
    types_instruction = "\n".join([f"- {t}" for t in tc_types])
    priority_instruction = f"\nOnly generate {priority_filter} priority test cases.\n" if priority_filter != "All" else ""
    extra_block = f"\nAdditional Instructions:\n{extra_instructions.strip()}\n" if extra_instructions.strip() else ""

    gherkin_instruction = """
STEPS FORMAT — USE GHERKIN (BDD):
Write Test Steps in Given/When/Then format:
  Given [precondition/context]
  When [action performed]
  Then [expected outcome]
  And [additional assertion if needed]
""" if use_gherkin else ""

    if has_reference:
        ref_cols = extract_columns_from_reference(ref_testcases)
        col_names = " | ".join(ref_cols) if ref_cols else "as shown in the reference"

        format_block = f"""
════════════════════════════════════════
⚠️ CRITICAL FORMAT INSTRUCTION — READ CAREFULLY:
════════════════════════════════════════
The user has provided REFERENCE EXAMPLES. You MUST follow them EXACTLY.

REFERENCE USER STORY:
{ref_story.strip()}

REFERENCE TEST CASES (copy this exact column structure):
{ref_testcases.strip()}

════════════════════════════════════════
FORMAT RULES (NON-NEGOTIABLE):
════════════════════════════════════════
1. Use EXACTLY these columns: {col_names}
2. Do NOT add any extra columns not in the reference
3. Do NOT remove any columns from the reference
4. TC ID format must match reference style (e.g. TC_001 - POSITIVE)
5. Steps format must match reference (numbered, space-separated)
6. Last column (status) must always be "Not Run"
7. Return ONLY the markdown table — no explanations, no extra text
8. Generate minimum 20 rows following this EXACT format
"""
    else:
        default_formats = {
            "Markdown Table": f"""Return ONLY a markdown table with these exact columns:
| TC_ID | Title | Type | Priority | Preconditions | Test Steps | Expected Result | Actual Result | Status |

- TC_ID format: {tc_id_prefix}_001, {tc_id_prefix}_002 ...
- Type: one of the types listed above
- Priority: High / Medium / Low
- Test Steps: numbered steps separated by semicolons
- Actual Result: leave as "—"
- Status: leave as "Not Run"
Return ONLY the markdown table, no extra text.""",

            "Numbered List": f"""Return test cases as a numbered list.
Each test case:
**{tc_id_prefix}_XXX | [TYPE] | [PRIORITY]**
- Title: ...
- Preconditions: ...
- Steps: 1. ... 2. ... 3. ...
- Expected Result: ...
- Status: Not Run
---""",

            "JSON": f"""Return ONLY a valid JSON array. Each object must have:
{{
  "tc_id": "{tc_id_prefix}_001",
  "title": "...",
  "type": "...",
  "priority": "High/Medium/Low",
  "preconditions": "...",
  "steps": ["step1", "step2"],
  "expected_result": "...",
  "actual_result": "",
  "status": "Not Run"
}}
Return ONLY the JSON array, no extra text.""",
        }
        format_block = default_formats.get(output_format, default_formats["Markdown Table"])

    prompt = f"""
{SYSTEM_PROMPT}

════════════════════════════════════════
USER STORY TO ANALYZE:
════════════════════════════════════════
{user_story.strip()}
════════════════════════════════════════

TASK: Generate a comprehensive test case suite covering:
{types_instruction}
{priority_instruction}{extra_block}{gherkin_instruction}

TEST DESIGN RULES:
1. Cover EVERY acceptance criterion with at least 2-3 test cases
2. For every positive flow write at least one negative counterpart
3. Identify all input fields → test boundary values (min, max, empty, invalid)
4. Consider: empty inputs, special characters, SQL injection, XSS strings
5. Include permission/role-based cases if roles are mentioned
6. Test UI states: loading, empty state, error state, success state
7. Write steps precise enough for any tester to execute without ambiguity
8. Generate EXACTLY {tc_count} test cases (no more, no less)

{format_block}
"""
    return prompt


def build_analysis_prompt(user_story: str) -> str:
    """
    Rewritten analysis prompt — forces the model to:
    1. Read the story section-by-section (Background, User Story, ACs, Notes)
    2. List EVERY AC individually with its own risk level
    3. Capture Additional Notes / constraints separately
    4. Write a multi-sentence summary that covers ALL flows (not just the dominant one)
    """
    return f"""
{SYSTEM_PROMPT}

You are analyzing a User Story for QA purposes. Your job is to extract ALL information —
do NOT summarize or skip any section, no matter how minor it seems.

════════════════════════════════════════
USER STORY TO ANALYZE (read every line):
════════════════════════════════════════
{user_story.strip()}
════════════════════════════════════════

INSTRUCTIONS — follow these steps in order:

STEP 1 — Read the BACKGROUND section. Note the system context, platform, and user types.

STEP 2 — Read the USER STORY line. Extract role, goal, and benefit.

STEP 3 — Read EVERY Acceptance Criterion (AC1, AC2, AC3 ...) one by one.
  For each AC, extract:
  - Its ID (AC1, AC2 ...)
  - Its full description (do not abbreviate)
  - Its individual risk: High if it involves security/money/data loss/lockout/auth;
    Medium if it involves UI behavior, validation, or timing;
    Low if it involves cosmetic/performance/display.

STEP 4 — Read the ADDITIONAL NOTES section (if present). Extract every constraint,
  limit, non-functional requirement, or edge case mentioned there.

STEP 5 — Based on all sections above, produce the JSON below.

════════════════════════════════════════
OUTPUT — Return ONLY this JSON object (no extra text, no markdown fences):
════════════════════════════════════════
{{
  "story_summary": "2-3 sentences covering ALL flows in the story including secondary flows like password reset, account recovery, or any other distinct user journey mentioned",
  "acceptance_criteria_count": <exact number of ACs found>,
  "risk_level": "High | Medium | Low  (overall — High if ANY AC is High risk)",
  "ac_coverage_map": [
    {{"id": "AC1", "description": "full AC text here", "risk": "High|Medium|Low"}},
    {{"id": "AC2", "description": "full AC text here", "risk": "High|Medium|Low"}},
    ... one entry per AC, do NOT skip any
  ],
  "identified_risks": [
    "specific risk 1 derived from the story",
    "specific risk 2",
    ...
  ],
  "suggested_tc_count": <number: at least 3 per AC + 2 per Additional Note>,
  "key_test_areas": [
    "one test area per AC — do not cluster, list each separately",
    ...
  ],
  "additional_notes_coverage": [
    "each constraint or non-functional requirement from Additional Notes section",
    ...
  ],
  "has_boundary_values": true/false,
  "has_roles": true/false,
  "has_integrations": true/false
}}

CRITICAL RULES:
- ac_coverage_map MUST have one entry for EVERY AC in the story — do NOT omit any
- story_summary MUST mention ALL distinct flows (e.g. if story has login AND forgot-password, mention both)
- additional_notes_coverage MUST list every item from the Additional Notes section
- If there are no Additional Notes, return an empty array []
- Return ONLY the JSON — no preamble, no explanation, no markdown code fences
"""


def build_plain_to_story_prompt(description: str) -> str:
    return f"""
{SYSTEM_PROMPT}

A non-technical user has described a software feature in plain English.
Convert it into a well-structured User Story following this EXACT format:

Background:
  [1-2 sentences about the system context]

User Story:
  As a [role], I want to [goal] so that [benefit]

Acceptance Criteria:
  AC1: [Specific, testable criterion]
  AC2: [Specific, testable criterion]
  AC3: [Specific, testable criterion]
  AC4: [Specific, testable criterion]
  AC5: [Specific, testable criterion]

Additional Notes:
  - [Any constraints, edge cases, or non-functional requirements implied]

USER'S PLAIN ENGLISH DESCRIPTION:
{description.strip()}

Return ONLY the formatted User Story. No explanations, no preamble.
"""


def build_multi_story_prompt(
    stories: list,
    tc_types: list,
    output_format: str,
    tc_id_prefix: str = "TC",
    priority_filter: str = "All",
    tc_count_per_story: int = 15,
    use_gherkin: bool = False,
) -> str:
    """Build a combined prompt for multiple user stories."""
    types_instruction = "\n".join([f"- {t}" for t in tc_types])
    priority_instruction = f"\nOnly generate {priority_filter} priority test cases.\n" if priority_filter != "All" else ""
    gherkin_instruction = "\nWrite all Test Steps in Given/When/Then (Gherkin/BDD) format.\n" if use_gherkin else ""

    stories_block = ""
    for i, story in enumerate(stories, 1):
        stories_block += f"""
────────────────────────────────────────
STORY {i}:
────────────────────────────────────────
{story.strip()}
"""

    return f"""
{SYSTEM_PROMPT}

════════════════════════════════════════
MULTIPLE USER STORIES — COMBINED TEST SUITE
════════════════════════════════════════
{stories_block}

TASK: Generate a COMBINED test case suite for ALL stories above covering:
{types_instruction}
{priority_instruction}{gherkin_instruction}

RULES:
1. Use TC_ID format: {tc_id_prefix}_S1_001, {tc_id_prefix}_S2_001 etc. (S1/S2 = story number)
2. Generate approximately {tc_count_per_story} test cases PER story
3. Do NOT mix test cases from different stories in the same row
4. Cover each story's acceptance criteria thoroughly
5. For every positive flow write at least one negative counterpart

Return ONLY a markdown table with columns:
| TC_ID | Story | Title | Type | Priority | Preconditions | Test Steps | Expected Result | Actual Result | Status |
"""


def build_gherkin_conversion_prompt(existing_tcs_markdown: str) -> str:
    """Convert existing test cases to Gherkin/BDD format."""
    return f"""
{SYSTEM_PROMPT}

Convert the following test cases so that the "Test Steps" column uses Gherkin BDD format (Given/When/Then/And).
Keep ALL other columns EXACTLY the same — do NOT change TC_ID, Title, Type, Priority, Preconditions, Expected Result, Actual Result, or Status.
Only rewrite the "Test Steps" column values into:
  Given [context]
  When [action]
  Then [outcome]
  And [extra assertion if needed]

EXISTING TEST CASES:
{existing_tcs_markdown.strip()}

Return ONLY the updated markdown table with the same headers and same number of rows.
"""


def build_automation_analysis_prompt(tcs_markdown: str) -> str:
    """
    Step 1 — Classifications + summary only (no Java code).
    Keeping Java code out of JSON avoids control-character parse errors.
    """
    return f"""
{SYSTEM_PROMPT}

You are a Senior Test Automation Engineer specializing in Selenium WebDriver with Java.

Analyze the test cases below and return ONLY a JSON object — no Java code yet.

════════════════════════════════════════
TEST CASES:
════════════════════════════════════════
{tcs_markdown.strip()}
════════════════════════════════════════

Classify each TC. Verdict rules:
- AUTOMATE: repetitive, stable UI, deterministic result (login, form submit, search, CRUD, navigation)
- PARTIAL: needs scaffold but some steps need manual check (file upload, CAPTCHA, OTP, email verify)
- MANUAL: subjective UX, exploratory, visual design, one-time setup, security pen-testing

Return ONLY this JSON (no markdown fences, no extra text):
{{
  "summary": {{
    "total_tcs": <number>,
    "automate_count": <number>,
    "partial_count": <number>,
    "manual_count": <number>,
    "automation_coverage_pct": <0-100>,
    "common_pages": ["LoginPage", "DashboardPage"],
    "common_actions": ["enterCredentials", "clickSubmit", "assertText"],
    "recommended_framework": "Selenium Java + JUnit 5 + Page Object Model",
    "estimated_automation_time": "X-Y hours"
  }},
  "classifications": [
    {{
      "tc_id": "TC_001",
      "title": "short title",
      "verdict": "AUTOMATE",
      "reason": "one sentence why",
      "selenium_action": "form_input | click | assertion | navigation | wait"
    }}
  ]
}}
"""


def build_automation_java_prompt(tcs_markdown: str, classifications: list, common_pages: list) -> str:
    """
    Step 2 — Generate AutoCaseTestSuite.java using TestNG + POM + extends BaseTest.
    Plain text output avoids JSON control-character issues.
    """
    automate_tcs = [c for c in classifications if c.get("verdict", "").upper() == "AUTOMATE"]
    automate_list = "\n".join([
        f"- {c['tc_id']}: {c['title']} (action: {c.get('selenium_action', '')})"
        for c in automate_tcs
    ])
    pages_list = ", ".join(common_pages) if common_pages else "MainPage"

    return f"""
{SYSTEM_PROMPT}

You are a Senior Test Automation Engineer. Generate ONLY AutoCaseTestSuite.java.
A separate BaseTest.java handles WebDriver lifecycle — your class just extends it.

FRAMEWORK: Selenium WebDriver 4 + TestNG + Page Object Model
CLASS NAME: AutoCaseTestSuite
EXTENDS: BaseTest

TEST CASES TO AUTOMATE:
{automate_list}

DETECTED PAGES (create static inner POM classes for these): {pages_list}

ALL TEST CASES (for locator context):
{tcs_markdown.strip()}

REQUIREMENTS:
1. Imports: org.testng.annotations.Test, org.testng.Assert, PageFactory, FindBy
2. public class AutoCaseTestSuite extends BaseTest — no @BeforeMethod/@AfterMethod here
3. Use this.driver and this.wait (inherited from BaseTest) — never create WebDriver yourself
4. One @Test(description="TC_ID: title") per TC in the automate list
5. camelCase method name per TC title
6. JavaDoc on each test: TC_ID + what it covers
7. Explicit waits via this.wait (WebDriverWait with Duration.ofSeconds)
8. Page Object inner classes using PageFactory pattern:
   - Constructor: PageFactory.initElements(driver, this) — NOT field-level findElement
   - @FindBy(id="...") or @FindBy(css="...") on each WebElement field
   - Action methods that use those fields
9. Realistic placeholder locators from context
10. Assert.assertEquals / Assert.assertTrue matching Expected Result column
11. If boundary TCs exist: one @DataProvider(name="boundaryData") + @Test(dataProvider=...) example

Return ONLY Java code — no markdown fences, no explanation. Pure Java.
"""


def build_automation_basetest_prompt(common_pages: list) -> str:
    """
    Generates BaseTest.java — WebDriver lifecycle + helpers for all test classes to extend.
    """
    return f"""
{SYSTEM_PROMPT}

You are a Senior Test Automation Engineer. Generate BaseTest.java for a Selenium + TestNG project.
All test classes extend this. It owns WebDriver lifecycle and shared utilities.

REQUIREMENTS:
1. Framework: Selenium WebDriver 4 + TestNG
2. WebDriverManager for ChromeDriver: io.github.bonigarcia.wdm.WebDriverManager
3. protected fields accessible to subclasses:
   - protected WebDriver driver
   - protected WebDriverWait wait
   - protected String baseUrl = "https://example.com"
4. @BeforeMethod: WebDriverManager.chromedriver().setup(), new ChromeDriver(),
   maximize window, set implicit wait 5s, init WebDriverWait with Duration.ofSeconds(10)
5. @AfterMethod(alwaysRun = true): null-safe driver.quit()
6. Helper methods:
   - protected WebElement waitForElement(By locator)
   - protected void waitForElementVisible(By locator)
   - protected String takeScreenshot(String testName) — uses TakesScreenshot, saves to /screenshots/
7. Implement ITestListener:
   - onTestFailure: auto-call takeScreenshot with test method name
   - onTestSuccess: log pass message
8. Use Duration.ofSeconds() everywhere — NOT deprecated int constructor for WebDriverWait
9. At the bottom as a block comment: a testng.xml snippet showing how to run AutoCaseTestSuite:
   <!DOCTYPE suite SYSTEM "http://testng.org/testng-1.0.dtd">
   <suite name="AutoCase Suite">
     <test name="Regression">
       <classes>
         <class name="AutoCaseTestSuite"/>
       </classes>
     </test>
   </suite>
10. All standard imports at top

Return ONLY Java code — no markdown fences, no explanation. Pure Java.
"""


def build_refinement_prompt(original_story: str, existing_tcs: str, feedback: str) -> str:
    return f"""
{SYSTEM_PROMPT}

You previously generated test cases for a user story. The user wants additional test cases.

ORIGINAL USER STORY:
{original_story.strip()}

EXISTING TEST CASES (follow the EXACT same column format):
{existing_tcs.strip()}

USER FEEDBACK / ADDITIONAL REQUIREMENTS:
{feedback.strip()}

Generate ADDITIONAL test cases that:
1. Do NOT duplicate existing test cases
2. Address the feedback provided
3. Use the EXACT same columns and format as the existing test cases above

Return ONLY the new rows as a markdown table with the same headers.
"""
