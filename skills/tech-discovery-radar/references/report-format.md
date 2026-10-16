# Korean discovery report

Use these six parts unless the user's requested format or depth calls for an
adaptation. Lead with the one or two most important choices. Distinguish inspected
source, user-provided facts, documentation claims, and assumptions. Preserve
official English technical names. Counts below are defaults, not quotas; reduce
any section when useful, relevant candidates are insufficient.

## 1. 프로젝트 기술 진단

Summarize purpose, users, core features, stack, architecture and data flow,
strengths, improvement areas, and facts needing verification. Give a brief
evidence-based maturity assessment without inventing a numeric score. State which
implementation paths were inspected and the limits of the analysis. A manifest
can establish a declared dependency, not correct integration or runtime behavior.

## 2. 고도화 키워드 레이더

Target 10–15 useful keywords. Explain why fewer are warranted if appropriate.
Use this card for each keyword:

### Official technical term

- **한 줄 설명:** Plain Korean definition and the problem it solves.
- **카테고리:** Relevant discovery domain.
- **발굴 이유:** Project-specific observation or unmet need.
- **적용 시나리오:** Concrete workflow or implementation boundary; typical adoption condition.
- **기대 효과:** Qualitative benefit; measurements required for any numerical claim.
- **도입 난이도:** 낮음 / 보통 / 높음, with a short reason.
- **추천 시점:** 지금 / 가까운 미래 / 확장 이후, with the trigger for adoption.
- **근거 수준:** 확인 / 추정 / 기회 제안; identify what is observed or unverified.
- **관련 코드:** Verified file/function and line when available; otherwise explicitly unavailable.
- **주의사항:** Implementation and maintenance costs, operational trade-offs, simpler alternative where relevant.

Include current official-source links and check dates near changing vendor claims.
Do not claim an absent implementation based on a package list or unsuccessful
search alone.

## 3. 우선 검토할 TOP 5

Rank up to five entries from the radar, with no new unrelated technologies.
For each, state why it ranks here, what adoption changes, implementation
complexity, ongoing operation and maintenance, evidence-based risk or opportunity
cost of deferral, and a possible incremental first step. When deferral has no
demonstrated downside, say so. Do not manufacture urgency for optional features.

## 4. 내가 몰랐을 가능성이 높은 기술 5가지

Offer up to five additional concepts distinct from the entire radar and TOP 5.
For each: definition, why knowing it matters, a project-specific possibility,
when experienced engineers consider it, learn now or later, and the condition
that makes it useful. Learning value is not a recommendation to install it.
Provide fewer if the project's scope does not support five useful new concepts.

## 5. 아직 도입하지 않아도 되는 기술

Choose about three technologies that could be excessive at this stage. For each,
explain its typical purpose, why present evidence does not justify its cost, and
the observable condition for reconsideration. Avoid blanket claims that a
technology is always bad or never useful.

## 6. 다음 탐색을 위한 질문

Provide up to five questions tied to the inspected project and recommendations.
Ask about decision-changing evidence, measurements, product needs, or trade-offs.
These are a learning agenda, not a demand that the user answer all at once.

Example: "업로드 API가 응답 전에 변환을 끝내야 하는가? Background Job으로
분리한다면 완료 상태 표시·실패 재시도·운영 비용은 어떻게 달라질까?"
