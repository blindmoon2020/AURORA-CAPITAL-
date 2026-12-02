"""Eleven locales for the client-facing surface.

Rules that keep a multi-language product honest:

* every key must exist in every locale. A missing key renders the English string wrapped in
  ⟦…⟧, so a translator (or a client) can see the gap instead of reading a wrong language;
* right-to-left is a property of the locale, not of the page: fa and ar set `dir=rtl`;
* numbers and money are formatted per locale, because "1,234.5" and "۱٬۲۳۴٫۵" are the same
  number to a machine and different numbers to a reader.
"""
from __future__ import annotations

from typing import Dict, List, Optional

LOCALES: Dict[str, Dict[str, object]] = {
    "fa": {"label": "فارسی", "rtl": True, "native": "فارسی"},
    "en": {"label": "English", "rtl": False, "native": "English"},
    "ar": {"label": "العربية", "rtl": True, "native": "العربية"},
    "ru": {"label": "Русский", "rtl": False, "native": "Русский"},
    "fr": {"label": "Français", "rtl": False, "native": "Français"},
    "de": {"label": "Deutsch", "rtl": False, "native": "Deutsch"},
    "tr": {"label": "Türkçe", "rtl": False, "native": "Türkçe"},
    "zh": {"label": "中文", "rtl": False, "native": "中文"},
    "ja": {"label": "日本語", "rtl": False, "native": "日本語"},
    "it": {"label": "Italiano", "rtl": False, "native": "Italiano"},
    "es": {"label": "Español", "rtl": False, "native": "Español"},
}

KEYS: List[str] = [
    "app", "tagline", "step_assessment", "step_identity", "step_portfolio",
    "start", "next", "back", "submit", "capital", "currency", "segment",
    "risk_profile", "model", "weights", "journal", "chart", "language",
    "login", "logout", "security", "disclaimer", "data_protection",
]

_STRINGS: Dict[str, Dict[str, str]] = {
    "fa": {
        "app": "آرورا", "tagline": "پلتفرم سرمایه‌گذاری و معاملات",
        "step_assessment": "ارزیابی روان‌شناختی", "step_identity": "احراز هویت",
        "step_portfolio": "سبد پیشنهادی", "start": "شروع", "next": "بعدی",
        "back": "بازگشت", "submit": "ثبت", "capital": "سرمایه", "currency": "ارز",
        "segment": "دسته ریسک", "risk_profile": "پروفایل ریسک", "model": "مدل سبد",
        "weights": "ترکیب", "journal": "ژورنال معاملات", "chart": "نمودار",
        "language": "زبان", "login": "ورود", "logout": "خروج",
        "security": "امنیت", "disclaimer": "هیچ بازدهی تضمین نمی‌شود",
        "data_protection": "داده مشتری رمزنگاری و پنهان‌سازی می‌شود",
    },
    "en": {
        "app": "AURORA", "tagline": "Investment and trading platform",
        "step_assessment": "Risk assessment", "step_identity": "Identity verification",
        "step_portfolio": "Proposed portfolio", "start": "Start", "next": "Next",
        "back": "Back", "submit": "Submit", "capital": "Capital", "currency": "Currency",
        "segment": "Risk segment", "risk_profile": "Risk profile", "model": "Portfolio model",
        "weights": "Allocation", "journal": "Trade journal", "chart": "Chart",
        "language": "Language", "login": "Sign in", "logout": "Sign out",
        "security": "Security", "disclaimer": "No return is guaranteed",
        "data_protection": "Customer data is encrypted and pseudonymised",
    },
    "ar": {
        "app": "أورورا", "tagline": "منصة الاستثمار والتداول",
        "step_assessment": "التقييم النفسي", "step_identity": "التحقق من الهوية",
        "step_portfolio": "المحفظة المقترحة", "start": "ابدأ", "next": "التالي",
        "back": "رجوع", "submit": "إرسال", "capital": "رأس المال", "currency": "العملة",
        "segment": "فئة المخاطر", "risk_profile": "ملف المخاطر", "model": "نموذج المحفظة",
        "weights": "التوزيع", "journal": "سجل التداول", "chart": "الرسم البياني",
        "language": "اللغة", "login": "تسجيل الدخول", "logout": "تسجيل الخروج",
        "security": "الأمن", "disclaimer": "لا يوجد عائد مضمون",
        "data_protection": "بيانات العميل مشفرة ومجهولة الهوية",
    },
    "ru": {
        "app": "AURORA", "tagline": "Инвестиционная и торговая платформа",
        "step_assessment": "Психологическая оценка", "step_identity": "Проверка личности",
        "step_portfolio": "Предлагаемый портфель", "start": "Начать", "next": "Далее",
        "back": "Назад", "submit": "Отправить", "capital": "Капитал", "currency": "Валюта",
        "segment": "Сегмент риска", "risk_profile": "Профиль риска", "model": "Модель портфеля",
        "weights": "Распределение", "journal": "Журнал сделок", "chart": "График",
        "language": "Язык", "login": "Вход", "logout": "Выход",
        "security": "Безопасность", "disclaimer": "Доходность не гарантируется",
        "data_protection": "Данные клиента шифруются и обезличиваются",
    },
    "fr": {
        "app": "AURORA", "tagline": "Plateforme d'investissement et de trading",
        "step_assessment": "Évaluation psychologique", "step_identity": "Vérification d'identité",
        "step_portfolio": "Portefeuille proposé", "start": "Commencer", "next": "Suivant",
        "back": "Retour", "submit": "Envoyer", "capital": "Capital", "currency": "Devise",
        "segment": "Segment de risque", "risk_profile": "Profil de risque",
        "model": "Modèle de portefeuille", "weights": "Répartition",
        "journal": "Journal des transactions", "chart": "Graphique",
        "language": "Langue", "login": "Connexion", "logout": "Déconnexion",
        "security": "Sécurité", "disclaimer": "Aucun rendement n'est garanti",
        "data_protection": "Les données clients sont chiffrées et pseudonymisées",
    },
    "de": {
        "app": "AURORA", "tagline": "Investment- und Handelsplattform",
        "step_assessment": "Psychologische Bewertung", "step_identity": "Identitätsprüfung",
        "step_portfolio": "Vorgeschlagenes Portfolio", "start": "Starten", "next": "Weiter",
        "back": "Zurück", "submit": "Senden", "capital": "Kapital", "currency": "Währung",
        "segment": "Risikosegment", "risk_profile": "Risikoprofil",
        "model": "Portfoliomodell", "weights": "Aufteilung",
        "journal": "Handelsjournal", "chart": "Diagramm",
        "language": "Sprache", "login": "Anmelden", "logout": "Abmelden",
        "security": "Sicherheit", "disclaimer": "Keine Rendite ist garantiert",
        "data_protection": "Kundendaten werden verschlüsselt und pseudonymisiert",
    },
    "tr": {
        "app": "AURORA", "tagline": "Yatırım ve işlem platformu",
        "step_assessment": "Psikolojik değerlendirme", "step_identity": "Kimlik doğrulama",
        "step_portfolio": "Önerilen portföy", "start": "Başla", "next": "İleri",
        "back": "Geri", "submit": "Gönder", "capital": "Sermaye", "currency": "Para birimi",
        "segment": "Risk segmenti", "risk_profile": "Risk profili", "model": "Portföy modeli",
        "weights": "Dağılım", "journal": "İşlem günlüğü", "chart": "Grafik",
        "language": "Dil", "login": "Giriş", "logout": "Çıkış",
        "security": "Güvenlik", "disclaimer": "Hiçbir getiri garanti edilmez",
        "data_protection": "Müşteri verileri şifrelenir ve anonimleştirilir",
    },
    "zh": {
        "app": "AURORA", "tagline": "投资与交易平台",
        "step_assessment": "心理评估", "step_identity": "身份验证",
        "step_portfolio": "建议投资组合", "start": "开始", "next": "下一步",
        "back": "返回", "submit": "提交", "capital": "资金", "currency": "货币",
        "segment": "风险分层", "risk_profile": "风险画像", "model": "组合模型",
        "weights": "配置", "journal": "交易日志", "chart": "图表",
        "language": "语言", "login": "登录", "logout": "退出",
        "security": "安全", "disclaimer": "不保证任何收益",
        "data_protection": "客户数据已加密并匿名化",
    },
    "ja": {
        "app": "AURORA", "tagline": "投資・取引プラットフォーム",
        "step_assessment": "心理評価", "step_identity": "本人確認",
        "step_portfolio": "提案ポートフォリオ", "start": "開始", "next": "次へ",
        "back": "戻る", "submit": "送信", "capital": "資本", "currency": "通貨",
        "segment": "リスク区分", "risk_profile": "リスクプロファイル", "model": "ポートフォリオモデル",
        "weights": "配分", "journal": "取引ジャーナル", "chart": "チャート",
        "language": "言語", "login": "ログイン", "logout": "ログアウト",
        "security": "セキュリティ", "disclaimer": "収益は保証されません",
        "data_protection": "顧客データは暗号化および匿名化されます",
    },
    "it": {
        "app": "AURORA", "tagline": "Piattaforma di investimento e trading",
        "step_assessment": "Valutazione psicologica", "step_identity": "Verifica dell'identità",
        "step_portfolio": "Portafoglio proposto", "start": "Inizia", "next": "Avanti",
        "back": "Indietro", "submit": "Invia", "capital": "Capitale", "currency": "Valuta",
        "segment": "Segmento di rischio", "risk_profile": "Profilo di rischio",
        "model": "Modello di portafoglio", "weights": "Allocazione",
        "journal": "Registro operazioni", "chart": "Grafico",
        "language": "Lingua", "login": "Accedi", "logout": "Esci",
        "security": "Sicurezza", "disclaimer": "Nessun rendimento è garantito",
        "data_protection": "I dati dei clienti sono cifrati e pseudonimizzati",
    },
    "es": {
        "app": "AURORA", "tagline": "Plataforma de inversión y trading",
        "step_assessment": "Evaluación psicológica", "step_identity": "Verificación de identidad",
        "step_portfolio": "Cartera propuesta", "start": "Comenzar", "next": "Siguiente",
        "back": "Atrás", "submit": "Enviar", "capital": "Capital", "currency": "Moneda",
        "segment": "Segmento de riesgo", "risk_profile": "Perfil de riesgo",
        "model": "Modelo de cartera", "weights": "Distribución",
        "journal": "Diario de operaciones", "chart": "Gráfico",
        "language": "Idioma", "login": "Iniciar sesión", "logout": "Cerrar sesión",
        "security": "Seguridad", "disclaimer": "Ninguna rentabilidad está garantizada",
        "data_protection": "Los datos del cliente se cifran y se pseudonimizan",
    },
}

DEFAULT_LOCALE = "fa"


def supported() -> List[Dict[str, object]]:
    return [{"code": code, "label": info["native"], "rtl": info["rtl"]}
            for code, info in LOCALES.items()]


def is_rtl(locale: str) -> bool:
    return bool(LOCALES.get(locale, {}).get("rtl", False))


def translate(key: str, locale: str = DEFAULT_LOCALE) -> str:
    if locale not in LOCALES:
        locale = DEFAULT_LOCALE
    value: Optional[str] = _STRINGS.get(locale, {}).get(key)
    if value is None:
        fallback = _STRINGS["en"].get(key, key)
        return f"⟦{fallback}⟧"
    return value


def bundle(locale: str = DEFAULT_LOCALE) -> Dict[str, object]:
    return {
        "locale": locale,
        "rtl": is_rtl(locale),
        "strings": {k: translate(k, locale) for k in KEYS},
        "locales": supported(),
    }


def missing_keys() -> Dict[str, List[str]]:
    """Which locale is short of which key. Empty dict means every locale is complete."""
    out: Dict[str, List[str]] = {}
    for code in LOCALES:
        missing = [k for k in KEYS if k not in _STRINGS.get(code, {})]
        if missing:
            out[code] = missing
    return out
