```python
import os
import re
import subprocess
import tempfile
from google import genai
from google.genai import types

GAME_FILE = "index.html"
ROADMAP_FILE = "ROADMAP.md"
LOG_FILE = "CHANGELOG.md"

with open(GAME_FILE, "r", encoding="utf-8") as f:
    current_code = f.read()

roadmap = ""
if os.path.exists(ROADMAP_FILE):
    with open(ROADMAP_FILE, "r", encoding="utf-8") as f:
        roadmap = f.read()

changelog = ""
if os.path.exists(LOG_FILE):
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        changelog = f.read()

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

prompt = f"""
너는 인디 전략 게임 시니어 개발자다.
[ROADMAP.md]에서 아직 완료되지 않은 가장 앞선 `[ ]` 단계 1개만 선택해 [현재 게임 코드]에 완벽히 구현하라.

[필수 규칙]
1. 기존 핵심 기능(4대 제국, 자연선택, 우성 교배, 페로몬 스킬, 둥지 진화 등)을 절대 삭제하거나 망가뜨리지 마라.
2. 생략 주석(`// ... existing code ...`)을 절대 쓰지 말고, 바로 실행되는 완전한 HTML 전체를 출력하라.
3. 출력 형식은 반드시 아래 3가지를 순서대로 포함하라:
   - 첫 줄: `SUMMARY: (이번에 구현한 단계와 핵심 내용 한 줄 요약)`
   - 코드 블록 1: ```html ... ``` 안에 완성된 index.html 전체
   - 코드 블록 2: ```markdown ... ``` 안에 완료한 항목을 `[x]`로 바꾼 ROADMAP.md 전체

[ROADMAP.md]
{roadmap}

[이전 업데이트 이력]
{changelog[-1500:]}

[현재 게임 코드]
{current_code}
"""

response = client.models.generate_content(
    model="gemini-2.5-pro",
    contents=prompt,
    config=types.GenerateContentConfig(max_output_tokens=65536),
)
text = response.text or ""

summary_match = re.search(r"SUMMARY:\s*(.+)", text)
summary = summary_match.group(1).strip() if summary_match else "로드맵 단계 자동 진화"

html_match = re.search(r"```html\s*(.*?)\s*```", text, re.DOTALL)
if not html_match:
    raise ValueError("HTML 코드 블록을 찾지 못했습니다.")

new_html = html_match.group(1).strip()

# 안전장치: HTML 절단 및 JS 문법 검사
if "</html>" not in new_html or "<script>" not in new_html:
    raise ValueError("HTML이 중간에 잘렸습니다. 업데이트를 취소합니다.")

scripts = re.findall(r"<script>(.*?)</script>", new_html, re.DOTALL)
if scripts:
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tmp:
        tmp.write(scripts[-1])
        tmp_path = tmp.name
    check = subprocess.run(["node", "--check", tmp_path], capture_output=True, text=True)
    os.remove(tmp_path)
    if check.returncode != 0:
        raise RuntimeError(f"JS 문법 오류 감지로 저장 취소:\n{check.stderr}")

# 검증 통과 시 저장
with open(GAME_FILE, "w", encoding="utf-8") as f:
    f.write(new_html)

roadmap_match = re.search(r"```markdown\s*(.*?)\s*```", text, re.DOTALL)
if roadmap_match and "ROADMAP" in roadmap_match.group(1):
    with open(ROADMAP_FILE, "w", encoding="utf-8") as f:
        f.write(roadmap_match.group(1).strip())

with open(LOG_FILE, "a", encoding="utf-8") as f:
    f.write(f"- {summary}\n")

print(f"업데이트 성공: {summary}")
```
