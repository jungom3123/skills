---
name: interview
description: Use when starting the local ebook workflow or conducting its persona design, independent virtual-reader interviews, and interview synthesis.
---

# Interview · 1.0

전자책 전체를 시작하는 요청이면 [WORKFLOW.md](../../WORKFLOW.md)를 읽고 Orchestrator 절차로 진입한다. 이 Skill은 아래 세 모드의 콘텐츠 업무만 담당한다. 상태·공식 저장은 Coordinator가 맡는다.

## persona_design

책의 독자·주제에 맞춘 페르소나 정확히 10개를 새로 설계한다. persona_id, persona_version, knowledge, purpose, blocker, constraints, expected_outcome, assumptions(origin provided/inferred)를 담는다. 실제 표본이 아니다. 다른 책의 인물을 재사용하지 않는다.

## interview

자기 카드·질문·자기 이전 응답만 받는다. 질문 생성 → 가상 응답 생성 → 응답에 따른 후속 질문 → 가상 추가 응답을 별도 배정으로 수행한다. 다른 인터뷰의 답변·종합을 읽지 않는다. 질문자가 답변을 대신 쓰지 않는다.

8개 탐색 영역은 situation, problem, attempts, priority, knowledge, constraints, materials, success다. 소설은 업무 수행 대신 독서 기대·이해·서사 경험으로 해석한다. 모든 발언은 가상 설정임을 유지한다.

최종 interview_record는 schema_version, interview_id, persona_id, persona_version, skill_version, data_type=simulated_interview, persona_assumptions, transcript, findings, open_questions를 담는다. transcript 항목은 turn_id,topic,question,answer다. finding에는 finding_id,problem,evidence_type=simulated_statement,validation_status=hypothesis,evidence_turn_ids를 포함한다. 같은 인터뷰에 실제 존재하는 답변 ID만 인용한다. 영역 충족·모순·독립성은 별도 QA에 기록한다.

## synthesis

검사를 통과한 서로 다른 페르소나 10건이 모두 있어야 시작한다. 반복 발언을 실제 수요 규모로 바꾸지 않는다. 상반된 요구·특수 상황·미확인 질문을 남기고 책 유형에 맞는 콘텐츠 가설로 연결한다. 산출물은 interview_refs,hypotheses,counterexamples를 포함한다.

통합 원고·상태 파일을 변경하거나 임의로 Agent를 늘리지 않는다. 각 단계는 root의 같은 실행 슬롯을 사용한다. 문장으로 쓰인 독립성 주장을 실행 기록 대신 제출하지 않는다.
