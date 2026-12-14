# Bài làm Ngày 27 · FinOps

Họ tên: Lê Hải Bắc
Mã sinh viên: 2A202603710

> Trả lời ngắn gọn, dẫn số liệu bạn chạy được. Câu hỏi đầy đủ nằm trong README của từng bài.

Số liệu lấy từ output trong `exercises/`: `ledger.txt`, `showback.md`, `cascade_sweep.txt` + `pareto.csv` + `pareto.png`,
`caching.txt`, `trap.txt`, `sampling.txt`, `gate_results.txt`. Các phép tính thêm (bài 1 câu 2, bài 3 câu 2) nằm ở
`extra_analysis.py`, output ở `extra_analysis.txt`.

## Bài 1 · Unit economics

1. Theo `ledger.txt`, **per call** A (Sonnet) tốn $0.0100 còn B (Haiku) tốn $0.0005, tức B **rẻ hơn 20 lần**. Nhưng
   **per resolved ticket** A tốn $0.1652 còn B tốn $0.6486, tức B **đắt hơn ≈ 3.93 lần**. Với 100 ticket, B tốn tổng $45.40.
   Trong đó human escalation chiếm $45.00 (30 ticket × $1.50), tức **99.1%**. Model call chỉ tốn $0.20 và tool $0.20.
   Term quyết định là escalation sang người, không phải giá token.
2. Escalation cost H là tham số tuyến tính trong cost per resolved:
   `A(H) = (3.20 + 8H) / 92` và `B(H) = (0.40 + 30H) / 70` (3.20 và 0.40 là cost model + tool của 100 ticket).
   Cho A = B ⇒ `H* = (3.20×70 − 0.40×92) / (30×92 − 8×70) = 187.2 / 2200 ≈ $0.0851/ticket`. Khi đó cả hai cùng
   ≈ $0.04218/resolved (đã kiểm bằng `extra_analysis.py`). Nếu escalation rẻ hơn ~$0.085 thì B (Haiku) rẻ hơn.
   Nếu đắt hơn thì A (Sonnet) rẻ hơn. Ở mức giả định $1.50, A thắng rõ.
3. "Requests served" và "per token" chỉ đo **đầu vào** và bỏ qua **kết quả**. Model rẻ per call có thể cần nhiều call hơn
   (B dùng 4 call so với 3 của A) và giải quyết ít ticket hơn (70% so với 92%). Phần không giải quyết bị đẩy sang người,
   và người đắt hơn token vài nghìn lần. Ngoài ra retry và loop của agent làm tăng số request, nên "request rẻ hơn" lại có
   thể đi kèm "ticket đắt hơn". Đội vận hành tối ưu theo chỉ số sai sẽ chọn nhầm B. Đơn vị đúng là **cost per resolved
   ticket**, với tử số gồm mọi model call, tool và escalation.

## Bài 2 · Visibility & attribution

1. Theo `showback.md` (chỉ prod): **acme** tốn nhất với $0.1320 (40.8%). Tiếp theo là lawfirm $0.1160 (35.8%), startup_x
   $0.0487 (15.1%) và `(untagged)` $0.0270 (8.3%). Tuy vậy nhóm `(untagged)` ($0.027, là req-012 với `team_id` null và
   không có tag tenant) **lớn hơn khoảng cách acme − lawfirm ($0.016)**. Nếu khoản này thuộc lawfirm thì xếp hạng đảo
   ngược. Vì vậy câu trả lời đúng là "acme, với điều kiện phần untagged không thuộc lawfirm". Cần dọn untagged trước khi
   trả lời chắc chắn. Theo feature, untagged là $0.0180 (5.6%, req-008 thiếu tag feature). Tỉ lệ spend prod thiếu tag
   bắt buộc là **5.8%** (req-007 thiếu user_id, req-008 thiếu feature).
2. Luật ở gateway (LiteLLM), chạy trước khi gọi provider:
   - Lấy tag từ **API key / virtual key**, không lấy từ client: key gắn sẵn `tenant`, `env` và `team_id`. Request hợp lệ
     luôn có key, nên luật này không chặn nhầm request nào.
   - Nếu thiếu `feature` thì gán mặc định theo route/endpoint (ví dụ `/support/*` → `support_chat`). Nếu thiếu `user_id`
     thì dùng `end_user` hoặc `service:<key_alias>`.
   - Tag vẫn thiếu sau bước trên: ở **prod** thì cho request chạy nhưng gắn `feature:unknown` và cảnh báo về owner của
     key (soft-enforce). Chỉ **chặn cứng ở dev/staging** hoặc với key mới, để lỗi tag bị bắt trước khi lên prod. Tag hỏng
     (`broken-tag`) thì bỏ và log lại.
   Như vậy `untagged_share` về 0 vì mọi request đều được gắn tag, mà không request hợp lệ nào bị từ chối.
3. Tôi bắt đầu bằng **showback**. Tag mới có 5.8% spend thiếu và tenant untagged đủ lớn để đảo thứ tự, nên tính tiền thật
   lúc này dễ tranh cãi. Showback cho các tenant thấy số liệu, tạo động lực sửa tag, rồi mới chuyển sang chargeback khi
   untagged < ~1–2% và số liệu khớp invoice. Rủi ro của showback: **không ai chịu trách nhiệm tài chính**. Tenant xem
   report nhưng không đổi hành vi (vẫn dùng Opus cho việc nhỏ), nên cost tiếp tục tăng. Cần đặt mốc thời gian chuyển
   sang chargeback và budget alert theo tenant.

## Bài 3 · Routing & cascade theo Pareto

1. Với gate 90%, ngưỡng được chọn là **0.6**: resolution 90.5%, escalate 17.4%, **$0.00199/resolved**. Gọi thẳng Sonnet
   tốn $0.00819/resolved (resolution 98.3%), nên cascade **tiết kiệm 75.6%** cost per resolved ticket. Mọi ngưỡng
   0.0–1.0 đều nằm trên đường Pareto (`pareto.csv`, `pareto.png`), riêng 0.0–0.3 trùng nhau vì không có confidence < 0.3.
2. Với `human_cost_usd=1.5` (`extra_analysis.txt`), ngưỡng tối ưu chuyển từ **0.6 lên 1.0**: resolution 98.3%,
   $0.03454/resolved. Cost per resolved giảm đều khi ngưỡng tăng: $0.334 ở 0.0, $0.159 ở 0.6, $0.0368 ở 0.9, $0.0345 ở
   1.0. Lý do là mỗi ticket không giải quyết được giờ tốn $1.50, gấp hàng trăm lần cost model (~$0.003–0.01/ticket).
   Tăng resolution thêm 1 điểm % rẻ hơn nhiều so với tiền gọi Sonnet thêm. Ngay cả ngưỡng 1.0 vẫn đắt hơn Sonnet-only
   **+1.2%** ($0.03454 so với $0.03413), vì nó trả Haiku vô ích cho mọi ticket. Kết luận: khi escalation sang người đắt,
   **gọi thẳng Sonnet tốt hơn mọi cấu hình cascade** trên tập eval này.
3. Ở `human_cost_usd=0`, cascade **ngưỡng 1.0** đắt hơn Sonnet-only ($0.00860 so với $0.00819/resolved, +5%). Ở ngưỡng
   1.0 mọi ticket bị escalate (100%), nên mỗi ticket **trả cả hai lần call**: Haiku (vô ích) cộng Sonnet. Câu trả lời cuối
   vẫn là của Sonnet nên resolution giống hệt (98.3%), còn cost tăng thêm đúng phần Haiku. Ngưỡng 0.9 (escalate 70.7%)
   vẫn rẻ hơn ($0.00620), nhưng cascade chỉ có lời khi đủ nhiều ticket dừng ở Haiku. Với human_cost=1.5 thì mọi ngưỡng
   đều đắt hơn Sonnet-only (xem câu 2).
4. Trước khi lên production cần:
   - Eval trên **traffic thật**, có nhãn, gồm cả phân phối ticket hiện tại. Tỉ lệ dễ/khó 70/30 ở đây là giả lập.
   - Kiểm **calibration** của confidence Haiku (confidence 0.6 có thật sự tương ứng ~X% đúng không), và kiểm theo từng
     nhóm ticket, ngôn ngữ, tenant. Ngưỡng tốt trung bình có thể tệ ở một nhóm.
   - Đo **latency/TTFT** của đường escalate (2 lần call nối tiếp) so với SLO, và đo cost thật có retry, tool, cache.
   - Ước lượng human_cost thật, vì câu 2 cho thấy nó đảo ngược quyết định.
   - Rollout qua shadow/canary, theo dõi resolution, CSAT và tỉ lệ reopen, chạy gate của bài 7 trước khi bật toàn bộ.

## Bài 4 · Prompt caching

1. Hit rate hoà vốn (Sonnet): **TTL 5 phút là 20.8%** (= 0.25/1.20), **TTL 1 giờ là 51.3%** (= 1/1.95). Nên trả thêm
   cho TTL 1 giờ khi traffic thưa: khoảng cách giữa hai request dùng chung prefix thường vượt 5 phút (ví dụ ban đêm,
   tenant nhỏ, batch theo giờ), khiến TTL 5 phút bị hết hạn liên tục và hit rate thực tế dưới 20.8%. Lúc đó TTL 1 giờ
   giữ hit rate trên 51.3%. Ngược lại, nếu traffic dày (100k request/ngày, prefix dùng lại liên tục) thì TTL 5 phút đã
   đạt hit cao mà premium ghi chỉ 1.25× thay vì 2×.
2. Cache key là toàn bộ prefix tính từ **đầu** prompt đến breakpoint. Đặt order ID (mỗi đơn một giá trị) lên đầu thì mỗi
   đơn có một prefix riêng: `shared_prefix_tokens` giữa hai đơn bằng 0. Chỉ đơn **lặp lại** mới hit, nên mô phỏng chỉ có
   **2 hit / 8 miss**, so với **9 hit / 1 miss** khi đặt prefix ổn định trước. Mỗi miss vẫn **ghi** 8,020 token prefix
   với hệ số 1.25×, nên hệ thống trả write premium gần như cho mọi request mà hầu như không được đọc lại. Kết quả là đắt
   hơn không cache. Ứng viên tương ứng ở bài 7 tăng cost **+11%**.
3. Ở hit 80%, request còn $0.01004. Phần output (500 token × $10/MTok = $0.005) chiếm **≈ 49.8%**. Phần input đã giảm từ
   $0.0164 xuống ~$0.0050, nên output giờ là term lớn nhất. Đòn bẩy tiếp theo là **cắt output**: giới hạn `max_tokens`,
   yêu cầu trả lời ngắn hoặc có cấu trúc (JSON gọn), bỏ phần lặp lại câu hỏi, giảm reasoning token. Sau đó là routing
   các request dễ sang Haiku (bài 3) và dùng Batch API cho tác vụ không cần realtime (−50%).
4. (tuỳ chọn) **Chưa chạy**, vì máy không có llama.cpp và model GGUF. Dự đoán: llama.cpp dùng lại KV cache theo
   **prefix token khớp từ đầu** (`cache_prompt`), nên cơ chế giống bài này. Layout prefix ổn định trước sẽ cho hit rate
   cao (~90% như mô phỏng) và TTFT thấp, vì chỉ phải prefill ~200 token suffix thay vì ~8,200 token. Layout order ID lên
   đầu sẽ có hit rate ≈ 0 và mỗi request phải prefill lại toàn bộ ~8k token, nên TTFT cao hơn nhiều lần (prefill tỉ lệ
   gần tuyến tính với số token trên CPU/GPU nhỏ). Khác với API là không có "write premium" bằng tiền, nhưng cái giá trả
   bằng compute và độ trễ.

## Bài 5 · Semantic-cache trap

1. Ở ngưỡng **0.85**: 8 hit, trong đó **7 false hit**, nên **false-hit rate = 88%** (`trap.txt`). Chỉ có 1 hit đúng
   ("giao hàng chủ nhật"). Một false hit nghĩa là khách hỏi đơn #48291 nhưng nhận trạng thái của đơn #48213: sai thông
   tin giao hàng hoặc hoàn tiền, có thể **lộ dữ liệu của khách khác** (số điện thoại 0903123456 và 0903123465 khác chủ),
   hoặc nhận mã giảm giá sai (SALE50 thay vì SALE20). Hậu quả là khiếu nại, mất niềm tin, và rủi ro pháp lý về dữ liệu
   cá nhân. Thiệt hại này lớn hơn nhiều so với tiền tiết kiệm được từ một lần gọi LLM.
2. Near-miss và paraphrase **chồng lấn** về similarity: near-miss nằm trong khoảng 0.826–0.930, paraphrase trong khoảng
   0.509–0.924. Ở **0.95** thì false hit = 0 nhưng **hit = 0**: cache vô dụng, mất toàn bộ paraphrase. Ở 0.90 vẫn còn
   6/7 false hit (86%), vì cặp SALE50/SALE20 có điểm 0.930, cao hơn cả paraphrase tốt nhất (0.924). Không có ngưỡng nào
   tách được hai nhóm, vì embedding đo độ giống **bề mặt** câu chữ, còn khác biệt quyết định đáp án nằm ở vài ký tự.
3. Entity guard (ở 0.85: còn 1 hit, 0 false) chỉ nhìn **token có chữ số**. Nó bỏ sót các khác biệt không chứa số, ví dụ:
   phủ định hoặc đối lập ("có" và "không", "được hủy" và "không được hủy", "trước" và "sau"); ngày tháng hoặc số viết bằng
   chữ ("thứ hai" và "thứ ba", "hai món" và "ba món", "tháng sau"); tên riêng, địa danh, sản phẩm không có số ("iPhone
   Pro" và "iPhone Plus", "Hà Nội" và "Đà Nẵng"); và ngữ cảnh người dùng (cùng câu "đơn của tôi đâu?" từ hai user khác
   nhau). Cần thêm cache key theo user/tenant, NER hoặc so khớp slot, và chỉ cache các intent không cá nhân hoá (FAQ,
   chính sách).
4. (tuỳ chọn) **Chưa chạy**, vì chưa có `GEMINI_API_KEY`. Dự đoán: embedding thật cho paraphrase điểm cao hơn (hiểu
   nghĩa, ví dụ "Bao lâu thì đơn hàng được giao?" ~0.9 thay vì 0.597). Nhưng embedding ngữ nghĩa còn **ít nhạy hơn** với
   chuỗi số như #48213 so với #48291, vì các mã này gần như vô nghĩa với model. Do đó near-miss có thể đạt điểm ~0.95–0.99.
   Bẫy vì vậy **nặng thêm**: cả hai nhóm cùng bị đẩy lên cao và vẫn chồng lấn, ngưỡng cao không còn tách được, và một hệ
   thống có hit rate "đẹp" dễ khiến đội tin tưởng hơn. Entity guard hoặc slot check càng cần thiết.

## Bài 6 · Log sampling

1. 50,000 log còn 8,538 log, **giảm 5.9×**. Giữ đủ **98/98 log ERROR**. Cost log (1M log/ngày, 4 KB/log) giảm từ
   $2.10/ngày xuống $0.36/ngày. Mức giảm thấp hơn "10–100×" vì dữ liệu giả lập có tỉ lệ trace phải giữ cao: **567/5,000
   trace (11.3%)** có WARN/ERROR, chậm hơn 10s hoặc cost > $1. Riêng các trace này đã giữ 5,670 log (66% số log còn lại),
   nên giới hạn trên chỉ là 50,000/5,670 ≈ 8.8×. Ngoài ra mỗi trace chỉ có 10 log với 60% là INFO (giữ 10%). Hệ thống
   thật có trace dài hơn, nhiều DEBUG hơn và tỉ lệ lỗi thấp hơn, nên mới đạt 10–100×.
2. Dùng chung `bucket(trace_id)` thì mọi log của một trace được **giữ hoặc bỏ cùng nhau**. Trace được giữ là trace đầy đủ
   (các bước của loop agent và tool call liền mạch), nên debug được cả request. Bucket còn **lồng nhau**: trace giữ DEBUG
   (bucket < 1%) chắc chắn cũng giữ INFO (< 10%). Tung đồng xu riêng từng log sẽ cho rất nhiều trace "lỗ chỗ" (giữ bước 2,
   mất bước 3), tốn tiền ingest mà không trace nào đọc được trọn vẹn. Bucket cũng deterministic: các service khác nhau
   tính cùng trace_id ra cùng quyết định mà không cần phối hợp.
3. Head sampling quyết định ở **đầu** request, khi chưa biết latency, cost hay lỗi. Nó sẽ bỏ sót ~90% trace chậm hơn 10s
   và ~90% trace cost > $1 (nếu giữ 10%). Đây chính là các outlier cần điều tra: agent loop lặp vô hạn, tool treo, prompt
   phình to làm tăng cost. Lỗi và WARN xảy ra giữa chừng cũng mất phần lớn. Tail sampling buffer trace đến khi kết thúc
   rồi mới quyết định, nên giữ được 100% các trường hợp này.
4. Giữ policy tail cho trace bất thường, và với trace bình thường thì:
   - Giữ một **baseline nhỏ có chủ đích**, ví dụ 1–2% trace bình thường **đầy đủ mọi level** (bucket < 0.01), để xem
     pattern trọn vẹn thay vì INFO rời rạc.
   - Luôn ghi **metrics hoặc span rút gọn** (latency, token, cost, số bước, tag) cho 100% request. Metrics rẻ hơn log
     nhiều, đủ để thấy pattern tổng thể.
   - Bật **sampling tạm thời** (tăng rate) theo feature, tenant hoặc trace_id cụ thể khi debug, có hạn giờ tự tắt.
   - Lưu bản đầy đủ vào **storage rẻ** (S3 hoặc archive, không index) với retention ngắn, rehydrate khi cần.
   - Đặt budget log theo ngày và alert khi volume vượt (ví dụ > $0.50/ngày ở quy mô trên).

## Bài 7 · Cut-validation gate

Kết quả `gate_results.txt` (baseline 100% Sonnet: eval 0.920, $0.00819/resolved):

| Ứng viên | Cost | Kết quả | Mã lỗi |
|---|---:|---|---|
| cascade Haiku → Sonnet, ngưỡng 0.6 | −76% | **PASS** (exit 0) | — |
| 100% Haiku 5.5 | −94% | **FAIL** (exit 1) | `eval_below_min`, `eval_regression` |
| bật cache nhưng order ID lên đầu | +11% | **FAIL** (exit 1) | `no_savings` |
| self-hosted scale-to-zero ban đêm | −17% | **FAIL** (exit 1) | `latency_p95`, `ttft_p95` |

1. Rẻ nhất là **100% Haiku**: $0.00049/resolved, rẻ hơn baseline 94%. Nó bị loại vì eval score **0.818 < 0.90** (min) và
   giảm 0.102 so với baseline 0.92, vượt mức cho phép 0.02. Nói cách khác, nó rẻ vì giải quyết sai nhiều hơn. Phần ticket
   hỏng sẽ đổ sang người hoặc làm mất khách, đúng cái bẫy của bài 1 và bài 3. Cascade 0.6 qua gate với eval 0.905 (giảm
   0.015), p95 latency 3,900 ms ≤ 4,000 và p95 TTFT 700 ms ≤ 800.
2. Scale-to-zero có p95 latency 9,400 ms và p95 TTFT 8,900 ms, do **cold start** của request đầu sau khi scale về 0
   (SLO là 4,000 và 800 ms). Cách giữ phần lớn khoản tiết kiệm 17%:
   - **Scale-to-one thay vì to-zero**: giữ 1 replica nhỏ ấm (min_replicas=1) ban đêm, các replica còn lại vẫn scale
     xuống. Trả 1 instance để loại cold start.
   - Hoặc **fallback sang API** (Haiku/Sonnet) khi không có instance ấm: request ban đêm đi qua API trong lúc instance
     khởi động. Traffic đêm thấp nên tiền API nhỏ.
   - Có thể kết hợp **pre-warm theo lịch hoặc dự báo** (khởi động trước giờ có traffic) và giảm cold start (giữ model
     trên local NVMe, image nhỏ, snapshot).
   Sau đó chạy lại gate để kiểm p95 TTFT ≤ 800 ms.
3. Mỗi lần "cắt cost" đều có rủi ro (thay đổi hành vi, độ trễ, độ phức tạp vận hành). Nếu cost **không giảm** thì đó là
   rủi ro không có lợi ích. Ứng viên order ID lên đầu giữ nguyên eval và latency nhưng **cost tăng 11%** ($0.0091 so với
   $0.00819), vì trả write premium mà gần như không có hit (bài 4). Nếu gate chỉ kiểm chất lượng thì thay đổi này sẽ được
   ship với nhãn "tối ưu cost" và âm thầm làm tăng hoá đơn. Gate phải kiểm chính mục tiêu của thay đổi. Dùng `>=` để cost
   bằng baseline cũng FAIL: không tiết kiệm thì không có lý do ship.
4. Vị trí gắn script:
   - **CI/CD**: chạy như một bước bắt buộc trong pipeline của mọi PR đổi cấu hình router, model, prompt hoặc cache layout
     và cấu hình inference. Eval set + replay traffic sinh file candidate, rồi `gate.py` trả exit 1 thì chặn merge.
   - **Trước khi đổi config router hoặc gateway** (LiteLLM, feature flag) và ở mỗi bước canary rollout (5% → 25% → 100%),
     chạy lại với số liệu canary thật. FAIL thì tự rollback.
   - Chạy định kỳ (nightly) trên config đang chạy để phát hiện drift.
   Quyền override: chỉ **owner của service hoặc tech lead cùng với người phụ trách FinOps** (two-person rule), qua cơ chế
   có ghi log (label PR `gate-override` + lý do + hạn hết hiệu lực). Không cho phép override `eval_below_min` nếu không có
   product owner đồng ý. Mọi override được review lại trong buổi FinOps hàng tuần.
