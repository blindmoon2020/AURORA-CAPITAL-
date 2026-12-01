# قدم ۴.۳۳ — ماشین وضعیت سفارش، کارت مدل، پایش انحراف

**ویرایش:** ۱.۰ · ۱ دسامبر ۲۰۲۶ · تست: ۸۶۱ سبز · قرارداد هسته: ۱۴۲ عضو

## ۱. ماشین وضعیت سفارش — `aurora/execution/order_state.py`

| ضعف قبلی (از بازبینی) | شاهد رفع در کد | تست |
|---|---|---|
| پر شدن‌ها ثبت می‌شد ولی چرخه عمر سفارش وجود نداشت | هفت وضعیت: `new, acked, partially_filled, filled, canceled, rejected, expired` | `test_a_partial_fill_keeps_the_order_open` |
| پر شدن پیش از تأیید کارگزار ممکن بود ثبت شود | `fill()` اگر وضعیت `acked` یا `partially_filled` نباشد خطا می‌دهد | `test_a_new_order_cannot_be_filled_before_the_broker_acks_it` |
| پر شدن تکراری کارگزار دوبار حساب می‌شد | `fill_id` تکراری نادیده گرفته می‌شود (idempotent) | `test_the_same_fill_id_twice_is_not_double_counted` |
| پر شدن بیش از مقدار سفارش بی‌صدا بریده می‌شد | `OrderError` پرتاب می‌شود، بریدن ممنوع | `test_an_overfill_raises_instead_of_clamping` |
| لغو بعد از پر شدن جزئی، مقدار پر شده را از دست می‌داد | `filled_qty` حفظ می‌شود و در رویداد ثبت می‌شود | `test_cancel_after_a_partial_fill_keeps_what_was_filled` |
| گذارهای نامجاز ممکن بود | `ALLOWED` و `_transition()` | `test_terminal_states_accept_nothing` |
| رد سفارش بدون دلیل | `reject()` با دلیل اجباری | `test_reject_requires_a_reason` |
| تاریخچه قابل حسابرسی نبود | هر گذار با مهر زمانی در `events` | `test_every_transition_is_logged_with_a_timestamp` |
| تطبیق با کارگزار دستی بود | `reconcile_with_broker()` اختلاف را گزارش می‌کند و خودسر اصلاح نمی‌کند | `test_reconcile_reports_a_quantity_mismatch` |

## ۲. کارت مدل — `aurora/governance/model_card.py`

قاعده سرمایه‌گذاری **پیش از دیدن نتیجه** قفل شده و در کد است: معامله خارج‌از‌نمونه ≥ ۳۰۰، نسبت سود ≥ ۱.۳، شارپ تعدیل‌شده ≥ ۰.۹۵، PBO ≤ ۰.۲۰.

| ضعف قبلی | شاهد رفع | تست |
|---|---|---|
| نتیجه مدل‌ها فقط در پیام کامیت بود | کارت با فرضیه، داده، پارامترها، درون/خارج نمونه، محدودیت‌ها | `test_the_rendered_card_states_the_verdict_and_the_rule` |
| امکان نوشتن «تأییدشده» با دست | `verdict()` قاعده را از اعداد بازمحاسبه می‌کند | `test_a_card_cannot_be_written_as_approved_by_hand` |
| نبود اثر انگشت پیکربندی | `config_hash()` روی پارامترها و جهان نمادها | `test_config_hash_changes_with_parameters` |

کارت واقعی روش روند در `docs/model_cards/trend_pullback_rulebook_1.0.md` تولید شد و **حکم آن «رد شده»** است: ۱۴۷ معامله، میانگین R −۰.۳۵۶.

## ۳. پایش انحراف — `aurora/monitoring/drift.py`

سه شکست که در نمودار سود یکسان دیده می‌شوند و باید جدا شوند: انحراف داده، انحراف مدل، کهنگی.

| ضعف قبلی | شاهد رفع | تست |
|---|---|---|
| پایش خودکار هفتگی وجود نداشت | `weekly_report()` با سه ورودی و وضعیت `stable/watch/drift` | `test_weekly_report_status_and_render` |
| تغییر توزیع ورودی دیده نمی‌شد | `psi()` و `ks_statistic()` بدون وابستگی بیرونی | `test_psi_is_large_when_the_distribution_shifts` |
| افت کیفیت مدل نسبت به کارت سنجیده نمی‌شد | `model_drift()` با آستانه افت ۲۵٪ | `test_model_drift_detects_a_halved_hit_rate` |
| داده کهنه بی‌صدا می‌ماند | `staleness()` با سقف سه روز | `test_staleness_uses_days` |

**باگ واقعی که تست گرفت:** پیاده‌سازی اول KS برای دو نمونه یکسان ۰.۳۳ برمی‌گرداند، چون در برابری مقدارها فقط یک طرف جلو می‌رفت. این همان خطایی است که انحراف کاذب می‌سازد و معامله را بی‌دلیل متوقف می‌کند.

## ۴. نقاط اتصال

| مسیر | کار |
|---|---|
| `GET /api/model-cards` | کارت مدل و قاعده سرمایه‌گذاری |
| `POST /api/order` | اجرای چرخه سفارش با گزارش تطبیق |
| `POST /api/drift` | گزارش هفتگی انحراف |

گزارش خودکار تصمیم نمی‌گیرد؛ بازآموزی خودکار روی داده منحرف، همان روشی است که مدل را چیز اشتباه یاد می‌دهد.
