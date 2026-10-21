# 전자책 제작 실행 절차

이 문서는 Claude Code 주 세션(Orchestrator)이 실행한다. 상태 처리용 Python은 모델을 호출하지 않는다. Agent 도구를 쓸 수 없으면 차단 사유를 보고한다. Skill은 interview와 research-asset 두 개다.

1. 사용자가 지정한 책 제작 폴더에서 기존 지침을 확인한다. 개발 플러그인 폴더와 책 제작 폴더를 분리한다. `scripts/ebook_workflow.py preflight --project-root <폴더>`를 실행하고 실제 동시 서브에이전트 한도(`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`, 미설정 시 20)와 렌더 도구를 확인한다. 권한 설정은 변경하지 않는다.
2. audience/topic/goal/length 네 입력을 JSON 파일로 받아 `start --payload <입력파일>`을 실행한다. 다른 선택은 기본값과 결정 기록을 사용한다. 실제 저자 경험은 제공 자료가 없으면 귀속하지 않는다.
3. `next`로 준비된 작업을 받는다. 실제 확인한 `host_child_capacity`를 next와 dispatch의 JSON에 전달한다. dispatch에서는 이를 생략할 수 없고 설정값 8을 실제 가용량이라고 추정하지 않는다. `dispatch --payload <task_id 및 host_child_capacity JSON>`로 슬롯과 패킷을 예약하고 packet_path와 packet_hash를 확인한다. 이 프로세스가 호스트 호출을 대신하지 않는다.
4. Agent 도구를 dispatch 결과의 `spawn.subagent_type`(`ebook-workflow:<역할>`)으로 호출한다. 대화를 상속하는 fork 서브에이전트는 쓰지 않는다. 프롬프트에는 패킷 경로, 제작 루트, 플러그인 경로, 지정 시도 디렉터리만 넣는다. child는 패킷의 역할 지침·허용 입력만 읽고 결과와 manifest만 쓴다. manifest의 artifact_id는 패킷 output_targets의 값(가변 산출물은 output_reservations의 prefix+next_number부터 순번, must_include는 재작업 시 반드시 재제출)만 쓴다. 다른 ID는 submit에서 거부된다. 부모 대화·다른 페르소나 답변을 복사하지 않는다. Agent 도구가 돌려준 agent id를 `record-spawn`에 기록한다. 서브에이전트는 백그라운드로 실행되며 완료 알림을 받은 뒤 `record-terminal`을 기록한다. 호출 성공 후 기록이 중단되면 실행 중인 서브에이전트 목록을 대조하고 기존 id를 연결한다. 새로 중복 배정하지 않는다.
5. 독립 작업만 빈 슬롯에 추가한다. 전체 Subagent는 최대 8개, 그중 Writer는 최대 4개다. 주 Orchestrator는 제외하며 다른 역할은 남은 전체 슬롯을 사용할 수 있다. 호스트의 실제 자식 가용량이 더 작으면 그 한도를 따른다. Writer가 4개로 찼어도 준비된 Editor·Research 등을 배정할 수 있다. intent 예약도 슬롯에 포함하고 실제 종료/미생성 확인 전에는 반환하지 않는다. 10개 인터뷰는 자기 카드별 질문→답변→후속질문→추가답변의 독립 배정으로 진행한다. 네 단계 모두 다른 실제 Agent ID를 기록한다. 자식 재위임은 금지한다(`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1`).
6. host 완료를 확인해 `record-terminal`을 기록하고 `submit --payload <manifest>`로 제출을 검증·등록한다. 자기 완료 선언만으로 공식 채택하지 않는다. QA 실패는 `fail`에 rule_id,target_id,root_cause_category,kind를 전달한다. 수정 필요 부분만 원 역할에 재배정한다. 영구 권한/인증/지원 불가 오류는 반복하지 않는다.
7. `next`가 advance_or_wait를 반환하면 실행 중 작업을 기다리거나 `advance`로 다음 단계의 필수 게이트를 검사한다. 게이트 오류를 수동 상태 변경으로 우회하지 않는다. 조사 자료·의견·허구를 구분하고 high-risk 미검증 사실을 후속 장의 확정 전제로 사용하지 않는다.
8. 요약은 직접 관계의 필드만 받고, 원문이 필요하면 `request-context`로 구간과 이유를 기록한다. 요약으로 사실을 검증하지 않는다. 입력 버전이 바뀌면 `impact`로 영향 범위와 판단 근거를 남긴다. 오래된 결과는 채택하지 않는다.
9. publication 단계에서 `publish`를 실행한다. 출판 변환이 블록별 citations에 첫 등장 순서로 번호를 매겨 본문에는 위첨자 [n]만 남기고 책 끝 ‘출처 및 참고자료’ 부록을 만든다(원고 파일은 바뀌지 않는다). 동결 원고의 DOCX를 PDF로 변환하고 모든 페이지 이미지를 실제로 본다. 페이지 번호·이미지 해시·검토 근거·통과 여부를 기록해 `review`로 최종 검토 패키지를 만든다. 렌더/한글/표/각주/링크를 검증하지 못하면 not_run 또는 실패로 남기고 최종 준비 상태로 넘기지 않는다.
10. 사용자에게 원고·DOCX·PDF 버전, 검증 범위, 출처·제한·수정 이력·사용량을 제시한다. 사용자가 그 manifest_hash를 명시적으로 승인한 실제 메시지/행위만 `approve`에 연결한다. source=human이라는 문자열만을 사용자 승인 근거로 만들지 않는다. 승인이 없으면 ready_for_final_review에서 기다린다. 수정은 revise→부분 재작업→새 QA/렌더/승인이다.

설계 단계는 네 작업으로 나뉜다. `BOOK-BIBLE`(독자 여정·voice·장별 outline) → 장마다 병렬 `BLUEPRINT-CHnn`(keywords, hook/beats/payoff storyline, CHnn-Snn 절 설계) → `DEPENDENCY-PLAN` → `QA-OUTLINE`(editor, storyline_arc·section_progression·keyword_coverage·reader_fit). outline QA가 통과해야 research로 넘어가며, research는 장마다 `RESEARCH-CHnn`으로 배정된다. Writer는 자기 장 blueprint와 자기 장·BOOK 범위의 research asset만 받고, 원고의 heading_level 2 블록은 blueprint sections의 title과 순서가 같아야 제출이 수락된다. 본문 텍스트에 URL이나 citations 문구가 들어 있으면 거부된다. 장 편집 QA는 voice_match·storyline_followed·examples_before_rules·reader_flow·hook_payoff를, 최종 분할 검토는 voice_match·reader_flow를 블록 근거와 함께 보고해야 게이트를 통과한다.

중단은 pause, 재개는 resume 후 status/next다. 실행 중 Agent는 먼저 호스트 interrupt 후 실제 종료 상태를 확인한다. pause는 새 배정을 멈추며 진행 중 모델 작업을 자동 종료한다고 주장하지 않는다. 비용은 관측치/추정치를 구분하고 숨은 모델 입력·금액은 unknown으로 둔다.

`agents/*.md`의 도구 allowlist는 Claude Code가 적용하지만 읽기·쓰기 파일 범위는 OS 격리가 아니다. 본 런타임은 등록 경계의 경로/해시/버전 검증과 변조 탐지를 제공한다. 실제 호스트 권한·스킬 검색·도구 노출·최종 시각 검토는 별도 실행 증거가 필요하다.
