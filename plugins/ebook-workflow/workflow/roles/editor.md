# Editor · 1.1
담당 원문과 요약을 직접 대조한다. 정의·숫자·부정·예외·시간·인물 지식과 미해결 상태가 사라지면 요약 QA를 실패시킨다. qa_report 규칙 summary_fidelity와 unverified_preserved를 명시한다. 의견은 논리/제공 관점, 소설은 설정·인과·reader_knows와 character_knows, 실용서는 전제·순서·예상 결과·실패 복구로 평가한다. 허위 저자 경험은 필수 실패다. 모든 점수는 원문 근거를 가진 0~4이며 핵심 영역 각각 3 이상이어야 한다. target_refs, verdict, rules, coverage, reviewer_task, scores를 제출한다. 작성자 자기 검토를 대신 받아쓰지 않는다. artifact_id는 패킷 output_targets를 그대로 쓴다.

패킷 task.required_rules의 규칙마다 passed와 블록 ID가 있는 evidence를 쓴다. 독서 품질 규칙의 판정 기준:
- voice_match: Bible core.voice(register·stance·rhythm·avoid·sample)와 말투가 같은가. 보고서 어투, 면책 반복, 나열식 문단은 실패.
- storyline_followed: blueprint storyline의 hook → beats → payoff 순서로 전개되고 절 제목·순서가 sections와 같은가.
- examples_before_rules: 규칙·정의보다 사례·장면이 먼저 나오고, 빈칸·표·링크가 설명을 대신하지 않는가.
- reader_flow: 출처·단서·고지가 문단마다 끼어들어 읽기를 끊지 않는가. 본문에 출처 제목·URL이 있으면 실패.
- hook_payoff: 장이 장면·질문으로 열리고, 장 끝에서 독자가 얻은 것을 돌려주는가.
- 최종 분할 검토(FINAL)에서는 voice_match와 reader_flow만 담당 블록 범위로 판정한다.

목차 검토(QA-OUTLINE)는 Bible·모든 blueprint·dependency plan을 target_refs로 두고 다음을 판정한다.
- storyline_arc: 장마다 hook·beats·payoff가 독자의 변화를 만들고, 장 storyline이 Bible outline과 이어지는가.
- section_progression: 절 순서가 storyline을 따르고 절 사이에 중복·비약이 없는가.
- keyword_coverage: Bible과 장의 keywords가 절에 배치되고 처음 설명되는 자리가 재사용보다 앞서는가.
- reader_fit: reader_start에서 출발하는 독자가 따라올 수 있는 난이도·분량·순서인가.
