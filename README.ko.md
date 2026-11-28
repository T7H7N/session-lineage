<h1><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner.svg">
  <img src="docs/assets/banner-light.svg" alt="session-lineage · 코딩 세션 사이의 인계">
</picture></h1>

긴 작업을 여러 세션이 이어받도록 노트와 수신함을 파일로 인계합니다.

[![License: MIT](https://img.shields.io/badge/license-MIT-32705E?style=flat)](LICENSE) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-32705E?style=flat) [![Tests on main](https://img.shields.io/github/actions/workflow/status/T7H7N/session-lineage/tests.yml?branch=main&label=tests&style=flat)](https://github.com/T7H7N/session-lineage/actions/workflows/tests.yml)

**[바로 시작](#내-저장소에서-2대까지-가-보기)**　·　[English](README.md) · 한국어

### 무엇을 해결하나요?

<table>
<tr>
  <td width="33%" valign="top"><img src="docs/assets/feature-1.svg" width="30" alt=""><br><strong>작업 노트</strong><br>작업 노트와 미결 요청을 프로젝트에 함께 보관합니다.</td>
  <td width="33%" valign="top"><img src="docs/assets/feature-2.svg" width="30" alt=""><br><strong>인계 기록</strong><br>이전 대를 마감할 때 커밋한 인계 기록을 대조합니다.</td>
  <td width="33%" valign="top"><img src="docs/assets/feature-3.svg" width="30" alt=""><br><strong>다음 담당자</strong><br>후임은 배턴을 확인한 뒤 자리를 이어받습니다.</td>
</tr>
</table>

<picture>
  <source media="(max-width: 600px)" srcset="docs/assets/workflow-compact.svg">
  <img src="docs/assets/workflow.svg" alt="이전 담당자의 기록과 미결 요청을 인계 꾸러미에 담고, 후임이 이를 확인한 뒤 자리를 맡습니다.">
</picture>

이전 담당자의 기록과 미결 요청을 인계 꾸러미에 담고, 후임이 이를 확인한 뒤 자리를 맡습니다.

<picture>
  <source media="(max-width: 600px)" srcset="docs/assets/usage-compact.svg">
  <img src="docs/assets/usage.svg" alt="프로젝트를 만들고 첫 담당자를 등록하는 터미널 예시.">
</picture>

프로젝트 폴더를 만든 뒤 첫 담당자를 등록하면 1대 착석 결과가 출력됩니다.

한 프로젝트를 여러 코딩 세션이 차례로 이어받을 때 쓰는 파일 기반 인계 프로토콜입니다. 프로젝트 폴더(**조종석**, cockpit)에는 작업 노트, 주인이 맡은 기간(**대**, generation)마다 한 권씩 쌓이는 일지, 수신함이 들어 있습니다. 물러나는 대의 일지에 적는 **배턴**(baton)은 다음에 할 일과 그 합격 조건을 알려 줍니다. 후임은 인계 전에 도착한 요청에도 답할 수 있습니다.

파이썬 명령은 로컬에서 실행됩니다. 프로젝트를 배정하고 다음 대화를 여는 일은 운영자가 합니다. `editor` 같은 주인 별칭은 파일에 적힌 이름표이고, 누가 그 별칭을 쓰는지는 운영자가 확인합니다. 앱 연동이나 백그라운드 서비스는 필요 없습니다.

## 대상 환경

- **만든 환경.** Claude Code(데스크톱 앱의 Code 탭과 CLI)에서 만들고 써 왔습니다. 두 시험 묶음은 CI에서 Ubuntu와 Windows, 파이썬 3.10~3.13으로 실행합니다.
- **에이전트 도구와 무관한 부분.** `tools/seat_min.py`, `tools/inbox_min.py`, 재현 스크립트는 파이썬 표준 라이브러리만 쓰고, 인계 점검에서 Git을 호출합니다. 일반 파일만 다루며 어떤 에이전트 도구의 훅 이벤트, 세션 기록, 세션 ID도 읽지 않습니다. `docs/`의 프로토콜은 운영자가 할 일을 특정 도구에 묶지 않고 설명합니다.
- **직접 맞출 부분.** 대화를 새로 열거나 비우는 방법, 모델 설정 변경, 컨텍스트 사용량 확인은 쓰시는 앱에 따라 다릅니다. Claude Code, Codex를 비롯한 에이전트 도구용 훅이나 어댑터는 이 저장소에 들어 있지 않습니다.

## 내 저장소에서 2대까지 가 보기

**5분 시작.** 릴리스 내용을 쓰기 가능한 빈 폴더에 복사하고 그 폴더에서 터미널을 엽니다. PowerShell이나 POSIX 셸에서 `python`이 파이썬 3.10 이상을 실행하는지 확인합니다. 1단계는 파이썬만 있으면 됩니다. 프로젝트 이름과 인계 파일 이름은 쓰이지 않은 새 이름으로 정합니다.

1. 프로젝트 폴더를 만들고 첫 주인을 기록합니다.

   ```console
   python -B tools/seat_min.py init blog-migration
   python -B tools/seat_min.py seat blog-migration --expect 0 --owner editor
   ```

   `Created blog-migration.`과 `Seated generation 1.`이 나오면 정상입니다. `blog-migration/cockpit.md`의 주인 칸과 새로 생긴 일지를 확인합니다. 여기서 멈춰도 됩니다.

2. **첫 인계까지 이어 가기.** 운영자에게는 PATH에 잡힌 Git, 이 폴더를 포함하는 작업 트리, 설정된 커밋 작성자, 스테이징과 커밋 권한이 필요합니다. 이 준비는 쓰시는 Git 클라이언트로 합니다. 물러나는 주인으로서 `blog-migration/cockpit.md`를 엽니다. `## Current work` 아래의 자리 표시 문구를 지우고 “Verify the preview feed before switching the public address.”라고 적습니다. `blog-migration/lineage/generation-1.md` 끝에 아래 줄을 덧붙입니다.

   ```markdown
   ## Baton
   Inspect both preview feed spellings. Pass if each reaches an Atom feed in at most one redirect.
   ```

3. `blog-migration/lineage/index.md`에서 1대 행의 `In tenure`를 `Closed`로 바꿉니다. `## Succession log` 아래에 `- Generation 1 closed.` 줄을 덧붙입니다. Git 클라이언트로 프로젝트 폴더 전체를 스테이징하고 커밋합니다. 그다음 아래 명령을 실행합니다.

   ```console
   python -B tools/seat_min.py close blog-migration
   python -B tools/seat_min.py pack blog-migration handoff.txt --handoff
   ```

   close는 배턴, 닫힌 행, 그에 맞는 로그 항목, 추적 파일이 깨끗한지를 확인한 뒤 꾸러미의 SHA-256을 출력합니다. pack은 완성된 파일을 조종석 밖에 아직 쓰이지 않은 이름으로 내놓습니다.

4. 운영자가 새 대화를 열거나, 앱의 초기화 기능으로 지금 대화를 비웁니다. 다음 대의 모델이나 추론 설정을 바꾸려면 새 대화를 열거나 기존 대화를 초기화한 뒤, 착석 명령을 실행하기 전에 바꿉니다([이유](docs/seating.md)). 들어오는 주인은 `handoff.txt`를 끝까지 읽고 피드 합격 조건을 확인합니다. 그 사이에 추가 기록이나 요청이 도착했다면 물러나는 주인이 변경을 커밋하고 close를 다시 실행한 뒤 새 이름으로 꾸러미를 만듭니다. 그 파일을 읽고 파일 이름을 착석 명령에 넘깁니다.

   ```console
   python -B tools/seat_min.py seat blog-migration --expect 1 --owner editor --pack handoff.txt
   ```

5. `Seated generation 2.`가 나오면 정상입니다. 새 행과 `lineage/generation-2.md`를 확인합니다. 같은 명령을 한 번 더 실행해 지난 대수가 거절되는지 확인한 뒤, 받아들여진 상태를 커밋합니다. CLI는 별칭, 대수, 꾸러미 전체를 커밋된 인계 내용과 대조합니다. 컨텍스트가 바뀌었는지는 운영자가, 다 읽었는지는 후임이 확인합니다.

`--expect`에 넣는 숫자는 이미 디스크에 있는 대수입니다. 새 별칭을 쓰려면 [후임 지명](docs/seating.md)을 봅니다. 시험은 실제 파일을 쓰고 Git 응답만 흉내 냅니다. 실제 Git 체크아웃과 앱 초기화에는 위의 운영자 단계가 필요합니다. 작업이 멈추면 [종료 상태와 복구 파일](tools/TOOLS.md)을 확인합니다. 착석 중 처리된 오류에서는, 쓰기 도구가 이전 파일을 되돌릴 수 있는 한 원래 파일이 보존됩니다.

## 선행 사례와 다른 점

| 프로젝트 | 그 구현에서 배운 것 | session-lineage가 그 문제를 다루는 방식 |
|---|---|---|
| [Session Handoff Kit](https://github.com/bens27/session-handoff-kit) | 체크포인트와 재시작 흐름이 재개 전에 소유권과 중복 인수를 확인한다. | 후임이 상주 노트를 끝까지 읽고 착석을 요청하면, 기록된 현재 대수가 지정한 값과 같을 때 지명된 자리를 이어받는다. |
| [Claude Sessions](https://github.com/hex/claude-sessions) | 교대 기록이 초기화를 넘어 계보를 보존하고, 들어오는 파일이 대기 중인 세션을 깨울 수 있다. | 새 컨텍스트는 운영자가 시작한다. 배턴, 이후의 추가 기록, 열린 메시지는 폴더에 남아 다음 독자를 기다린다. |
| [Gas Town](https://github.com/gastownhall/gastown/blob/94cc82289d2ead275a62e1db4ef1d4ada4a1f98e/docs/concepts/identity.md) | 지속되는 역할 신원 덕분에 세션이 바뀌어도 작업을 같은 주소로 찾을 수 있다. | 자리의 폴더가 곧 주소다. 메시지마다 전달 시점의 양쪽 자리와 대수를 기록한다. |
| [Gas City](https://github.com/gastownhall/gascity/blob/6dce31bbb68e31a95482815050a0ace951be47ce/engdocs/architecture/messaging.md) | 관련 메일을 한데 묶는 것과 이 회신이 어느 요청에 답하는지 밝히는 것은 별개다. | 회신은 요청 파일 이름 하나를 인용한다. 그 요청을 닫아도 같은 주제의 다른 요청은 열린 채 남는다. |
| [agent-loom](https://github.com/osteele/agent-loom/blob/c19bc63f2da3e7c563118949893ec98367c9465f/README.md) | 주인 지정과 미결 의무 목록이 모호한 수신자와 밀린 답을 드러낸다. | 보내는 쪽은 이웃 폴더를 바로 지정할 수 있다. 주인 별칭으로 보낼 때는 그 별칭을 쓰는 점유된 자리가 정확히 한 곳이어야 한다. 수신자마다 자기 처분을 따로 남긴다. |
| [Overstory](https://github.com/jayminwest/overstory/releases) | 릴리스 이력에, 이전 실행의 늦은 완료가 새 실행의 완료로 오인된 사례가 적혀 있다. | 재현 예제는 옛 회신이 도착하기 전에 후속 요청을 열고, 두 처분이 끝날 때까지 그 바이트가 그대로인지 확인한다. |
| [agent-session-lineage](https://raw.githubusercontent.com/TardisBooo/agent-session-lineage/18ceca22f71596919a1c1e9b7b0864cc7fe381f4/README.md) | 미리보기판이 기존 세션 기록을 읽기 전용으로 색인하고, 기록된 관계와 실험적인 자체 인계를 구분한다. | 여기서는 자리를 받는 행위가 다음 일지와 주인 블록을 쓴다. 별도의 읽기 전용 추적이 회신에서 요청과 양쪽 처분까지 따라간다. |
| [agent-mailbox](https://api.github.com/repos/mbackschat/agent-mailbox) | 수신자별 색인이 세션을 넘어 메시지 ID로 전달을 추적한다. | 회신은 검토하는 자리에 있는 요청 파일을 이름으로 가리킨다. 요청한 쪽은 양쪽 처분을 모두 확인할 수 있다. |

이 비교는 검토 시점에 열람할 수 있었던 링크된 문서와 소스 리비전을 대상으로 했고, 각 프로젝트를 실제로 운영해 측정한 것은 아닙니다. 인계와 수신함 설명은 [재시작 점검](https://raw.githubusercontent.com/bens27/session-handoff-kit/2509edfa6a6140afa1f3c5a1010a7422c2e31044/skills/session-handoff/hooks/restart_preflight.py), [교대 안내](https://raw.githubusercontent.com/hex/claude-sessions/1bffb839754748f7201ff08678d6ad0549c2115c/skills/rotate/SKILL.md), [전달 프로토콜](https://api.github.com/repos/mbackschat/agent-mailbox/contents/COMMUNICATION.md?ref=725c71806d2ba4dab8d062a1f8683eaa9868fb0f)을 참고했습니다. 조사한 기록에서는, 요청 한 건이 양쪽 주인이 모두 바뀌는 동안 대별 증거와 함께 끝까지 처리된 사례를 찾지 못했습니다. [두 자리 재현 예제](examples/two-seat-roundtrip/REPRODUCE.md)는 독자가 직접 다시 만들어 확인할 수 있는 가상의 주고받기를 제공합니다.

## 시험이 입증하는 것

착석 점검은 `python -B tools/test_seat_min.py -v`로 실행합니다. 이 시험은 실제 임시 파일을 쓰고 Git 응답만 흉내 냅니다.

| 메서드 | 확인하는 성질 |
|---|---|
| `test_two_generations` | 꾸러미에 노트 전체, 추가 기록까지의 배턴, 열린 수신함이 실린다. 지명된 별칭이 2대를 한 번만 받는다. |
| `test_write_failure_preserves_previous_generation` | 일지, 색인, 주인 노트 교체를 차례로 실패시킨다. 쓰기 도구가 이전 파일을 되돌릴 수 있으면 바이트가 원본과 같고 재시도가 성공한다. |
| `test_duplicate_seating` | 이미 받아들여진 요청을 반복하면 지난 대수 때문에 실패하고 파일은 바뀌지 않는다. |
| `test_occupied_seat` | 배턴이 준비되고 조종석이 깨끗하며 대수가 맞아도, 배정되지 않은 별칭은 거절된다. |
| `test_close_without_baton` | 배턴이 없으면 저장소 검사 전에 close가 막히고 파일은 그대로 남는다. |
| `test_missing_empty_quoted_and_duplicate_batons` | 코드 블록 안의 예시, 빈 본문, 중복 제목은 배턴을 대신할 수 없다. |
| `test_dirty_untracked_and_unverifiable` | 변경된 파일, 추적되지 않는 파일, 저장소 조회 실패는 close를 막는다. |
| `test_no_overwrites` | 이미 있는 출력, 조종석 안의 꾸러미, 이미 있는 조종석, 잡혀 있는 잠금은 작업을 멈춘다. 먼저 만들고 있던 쪽의 빈 디렉터리는 그대로 남는다. |
| `test_incomplete_recovery_retains_originals` | 되돌리는 중에 두 번째 실패가 나면 원본, 중간 일지, 진행을 막는 잠금이 남는다. |
| `test_stale_pack_after_addendum` | 추가 기록이 생기면 옛 꾸러미는 무효가 된다. CLI는 다시 만든 꾸러미를 받는다. |
| `test_closed_row_and_event_required` | close와 착석 모두 일지 링크, 닫힌 행, 정확히 하나인 일치 항목을 확인한다. |
| `test_lock_cleanup_reports_applied_state` | 성공 뒤에 남은 잠금과 거절 뒤에 남은 잠금은 서로 다른 종료 상태를 낸다. |
| `test_interrupted_pack_never_claims_final_name` | 자식 프로세스가 준비 단계에서 종료된다. 부분 바이트는 임시 파일에만 들어 있다. |
| `test_inbox_change_during_verification` | 깨끗한 트리 확인 중에 열린 요청을 고치면 인계가 무효가 된다. |
| `test_visible_baton_and_line_endings` | 눈에 보이는 들여쓴 제목과 맨 앞 BOM은 동작한다. 주석은 배턴이 될 수 없다. CRLF 기록은 줄 끝을 유지한다. |
| `test_reading_copy_and_handoff` | 현재 배턴이 없는 대는 인계를 낼 수 없다. 나중의 작업 사본은 자기 앞 대를 밝힌다. |

수신함과 왕복 점검은 `python -B tools/test_inbox_min.py -v`로 실행합니다.

| 동작 | 메서드 | 확인하는 성질 |
|---|---|---|
| 인계 | `test_late_reply_traces_across_both_handoffs` | 양쪽 주인이 모두 바뀐다. 추적은 후임들의 회신과 처분을 전임들의 요청에 잇고, 결과가 작업 노트까지 닿는다. |
| 재시도 | `test_filename_reuse_preserves_state` | 열려 있든 처리됐든 이미 쓰인 파일 이름은 중복을 명시적으로 허용해도 전달을 막는다. 모든 파일의 바이트가 유지된다. |
| 후속 요청 | `test_followup_stays_open_through_redelivery` | 두 번째 요청은 전달부터 늦게 온 사본의 처분까지 열린 채 바이트가 같다. |
| 경로 지정 | `test_self_delivery_refused` | 폴더로든 별칭으로든 자기 자신에게 보내면 쓰지 않고 실패한다. |
| 경로 지정 | `test_ambiguous_owner_refused` | 같은 주인 별칭을 쓰는 점유된 폴더가 둘이면 전달 없이 거절된다. |
| 중복 | `test_renamed_body_can_only_be_read` | 다른 이름으로 온 같은 회신은 거절된다. 명시적인 재전달은 읽음으로만 처리할 수 있다. 적용된 회신은 하나만 남는다. |
| 닫기 | `test_close_scope_is_one_named_request` | 요청 하나는 한 번만 닫히고, 같은 안내서에 대한 다음 요청은 열린 채 남는다. |
| 보류 | `test_hold_and_rejection_keep_evidence` | 보류된 요청은 풀리는 조건과 함께 열려 있다. 닫을 때 반려와 그 이유가 추적에 기록된다. |
| 인용 | `test_citation_must_name_a_request_from_recipient` | 모르는 파일 이름, 경로, 다른 자리에서 온 요청은 회신의 부모가 될 수 없다. |
| 재현 | `test_published_roundtrip_replays_byte_for_byte` | 새 폴더에서 다시 만들면 두 꾸러미와 추적을 포함해 공개된 파일 구성과 내용이 정확히 같게 나온다. |
| 본문 바이트 | `test_body_file_identity_survives_hold_and_filing` | CRLF 본문 바이트가 보류와 닫기를 거쳐도 유지된다. 중복 검사는 그 바이트를 거절하고 LF로 바뀐 것은 구별한다. |
| 복구 | `test_archive_move_failure_can_be_retried` | 보관 이동이 실패하면 열린 메시지가 바이트 그대로 복원된다. 재시도하면 정상 처리된다. |
| 복구 | `test_archive_recovery_retains_message` | 이동도 복원도 실패하면 원본 메시지와 대기 중인 처분이 확인용으로 보존된다. |
| 전달 | `test_delivery_cleanup_and_contention` | 수신 폴더가 잠겨 있으면 메시지를 전달하지 않는다. 전달한 뒤 잠금 해제에 실패하면 전달은 끝났고 잠금이 남았다고 알린다. |
| 전달 | `test_interrupted_delivery_leaves_final_name_free` | 자식 프로세스가 13바이트를 쓰고 종료된다. 잠금 둘은 남고 수신함의 최종 이름은 비어 있다. |

## 요청 하나를 두 번의 인계에 걸쳐 따라가기

`session-lineage` 루트에서 아직 쓰이지 않은 대상 이름으로 아래 명령을 실행합니다. 네트워크 없이 실행됩니다. 안내서 링크 검토는 닫히고, 앵커 검토는 열린 채 남고, 늦게 온 사본은 읽음 처분을 받습니다. [재현 단계](examples/two-seat-roundtrip/REPRODUCE.md), [기록된 추적](examples/two-seat-roundtrip/record/trace.txt), [수신함 프로토콜](docs/inbox.md)을 참고합니다.

```console
python -B examples/two-seat-roundtrip/replay.py review-run
```

## 예제로 이어 가기

[블로그 이전 예제](examples/REPRODUCE.md)를 3대까지 재현해 봅니다. [들어온 꾸러미](examples/incoming-pack.txt)와 [닫힌 요청](examples/blog-migration/inbox/closed/feed-check.md)을 비교해 봅니다. 공개 주소를 전환할지는 여전히 운영자가 정합니다.

자리를 맡기 전에 [프로토콜](docs/protocol.md), [착석](docs/seating.md), [재임](docs/tenure.md)을 읽습니다. [마감](docs/closing.md), [폴더 한도](docs/folders.md), [수명 주기](docs/lifecycle.md), [계기](docs/gauges.md)는 해당 결정이 필요할 때 참고합니다. 종료 코드와 파일 점검은 [명령 결과와 복구](tools/TOOLS.md)에 있습니다. CLI는 신뢰할 수 있는 로컬 작성자 한 명을 전제로 합니다. 컨텍스트 전환 확인, 임계값 설정, 커밋은 운영자가 합니다.

세부 문서(`docs/`, `tools/TOOLS.md`, 예제 안내)는 영어로만 제공됩니다.

## 의견 남기기

써 보셨다면 잘 된 점과 걸린 점을 [Discussions](https://github.com/T7H7N/session-lineage/discussions)에 남겨 주세요. 버그는 [Issues](https://github.com/T7H7N/session-lineage/issues)로 알려 주세요.
