"""Templates HTML transaccionais — compatíveis com clientes de email."""

from __future__ import annotations

import html
import base64

from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue
from app.infrastructure.email.brand_assets import (
    BRAND_NAME,
    BRAND_TAGLINE,
    COLOR_AMBER,
    COLOR_BORDER,
    COLOR_MUTED,
    COLOR_NAVY,
    COLOR_SURFACE,
    COLOR_TEAL,
    COLOR_TEAL_LIGHT,
    COLOR_TEXT,
    get_brand_logo_data_uri,
)


def _esc(value: str) -> str:
    return html.escape(value, quote=True)


def _icon_uri(svg: str) -> str:
    encoded = base64.b64encode(svg.strip().encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def _brand_logo_html(*, max_width: int = 220) -> str:
    logo_uri = get_brand_logo_data_uri()
    if logo_uri:
        return (
            f'<img src="{logo_uri}" width="{max_width}" alt="{_esc(BRAND_NAME)}" '
            f'style="display:block;margin:0 auto;max-width:{max_width}px;width:100%;height:auto;border:0;"/>'
        )
    return (
        f'<span style="display:inline-block;font-size:24px;font-weight:800;letter-spacing:-0.02em;'
        f'color:{COLOR_SURFACE};">'
        f'ViabilizA<span style="color:{COLOR_AMBER};">+</span> África'
        f"</span>"
    )


ICON_SHIELD = _icon_uri(
    f"""<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24"
    fill="none" stroke="{COLOR_TEAL}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
    <path d="m9 12 2 2 4-4"/>
    </svg>"""
)

ICON_LOCK = _icon_uri(
    f"""<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24"
    fill="none" stroke="{COLOR_AMBER}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="3" y="11" width="18" height="11" rx="2" ry="2"/>
    <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
    </svg>"""
)

ICON_KEY = _icon_uri(
    f"""<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 24 24"
    fill="none" stroke="{COLOR_SURFACE}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="8" cy="15" r="4"/>
    <path d="m10.5 12.5 8-8"/>
    <path d="m18 2 4 4"/>
    <path d="m14 6 4 4"/>
    </svg>"""
)

ICON_MAIL = _icon_uri(
    """<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 24 24"
    fill="none" stroke="#ffffff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="2" y="4" width="20" height="16" rx="2"/>
    <path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>
    </svg>"""
)

GRADIENT_BAR = (
    f"linear-gradient(90deg,{COLOR_NAVY} 0%,{COLOR_TEAL} 35%,{COLOR_AMBER} 68%,{COLOR_TEAL_LIGHT} 100%)"
)
GRADIENT_CTA = (
    f"linear-gradient(118deg,{COLOR_NAVY} 0%,{COLOR_TEAL} 38%,{COLOR_AMBER} 100%)"
)
GRADIENT_HEADER = (
    f"linear-gradient(145deg,{COLOR_NAVY} 0%,#023048 42%,{COLOR_TEAL} 100%)"
)


def render_signup_otp_email(
    *,
    full_name: str,
    otp_code: str,
    expires_minutes: int,
    lang: str = "pt",
) -> tuple[str, str]:
    """Retorna (text/plain, text/html) para email OTP de registo em PT, EN ou FR."""
    norm_lang = normalize_report_lang(lang)
    is_en = norm_lang == "en"
    is_fr = norm_lang == "fr"
    default_user = trilingue(norm_lang, "Utilizador", "User", "Utilisateur")
    safe_name = _esc(full_name.strip() or default_user)
    safe_otp = _esc(otp_code)
    digits = " ".join(safe_otp)

    if is_en:
        greeting = "Hello"
        thank_you = f"Thank you for choosing {BRAND_NAME}."
        intro = "Use this OTP code to complete registration and verify your account:"
        valid_txt = f"Valid for {expires_minutes} minutes."
        warn_txt = f"Never share this code with anyone, even if someone claims to represent {BRAND_NAME}."
        regards = "Best regards,"
        team_lbl = f"{BRAND_NAME} Team"
        code_title = f"Verification code — {BRAND_NAME}"
        code_badge = "Verification code"
        expires_lbl = f"Expires in <strong style='color:#059669;'>{expires_minutes} minutes</strong>"
        footer_note = "If you did not request this registration, please ignore this email. Your account will not be created without the code."
    elif is_fr:
        greeting = "Bonjour"
        thank_you = f"Merci d'avoir choisi {BRAND_NAME}."
        intro = "Utilisez ce code OTP pour finaliser votre inscription et vérifier votre compte :"
        valid_txt = f"Valable pendant {expires_minutes} minutes."
        warn_txt = f"Ne partagez jamais ce code avec qui que ce soit, même si une personne prétend représenter {BRAND_NAME}."
        regards = "Cordialement,"
        team_lbl = f"L'équipe {BRAND_NAME}"
        code_title = f"Code de vérification — {BRAND_NAME}"
        code_badge = "Code de vérification"
        expires_lbl = f"Expire dans <strong style='color:#059669;'>{expires_minutes} minutes</strong>"
        footer_note = "Si vous n'êtes pas à l'origine de cette inscription, ignorez cet e-mail. Votre compte ne sera pas créé sans ce code."
    else:
        greeting = "Olá"
        thank_you = f"Obrigado por escolher {BRAND_NAME}."
        intro = "Utilize este código OTP para concluir o registo e verificar a sua conta:"
        valid_txt = f"Válido por {expires_minutes} minutos."
        warn_txt = f"Nunca partilhe este código com ninguém, mesmo que alguém se identifique como {BRAND_NAME}."
        regards = "Cumprimentos,"
        team_lbl = f"Equipa {BRAND_NAME}"
        code_title = f"Código de verificação — {BRAND_NAME}"
        code_badge = "Código de verificação"
        expires_lbl = f"Expira em <strong style='color:#059669;'>{expires_minutes} minutos</strong>"
        footer_note = "Se não solicitou este registo, ignore este email. A sua conta não será criada sem o código."

    html_lang = norm_lang
    text_body = (
        f"{greeting} {full_name.strip() or default_user},\n\n"
        f"{thank_you}\n"
        f"{intro}\n\n"
        f"  {otp_code}\n\n"
        f"{valid_txt}\n\n"
        f"{warn_txt}\n\n"
        f"{regards}\n"
        f"{team_lbl}\n"
    )

    html_body = f"""<!DOCTYPE html>
<html lang="{html_lang}">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>{code_title}</title>
</head>
<body style="margin:0;padding:0;background:linear-gradient(165deg,#eef8f4 0%,#f8fafc 45%,#f3faf7 100%);background-color:#f4f6f8;font-family:'Segoe UI',Roboto,Arial,sans-serif;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background:linear-gradient(165deg,#eef8f4 0%,#f8fafc 45%,#f3faf7 100%);background-color:#f4f6f8;padding:32px 16px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="max-width:520px;background:#ffffff;border-radius:16px;overflow:hidden;border:1px solid #e5e7eb;box-shadow:0 18px 48px -24px rgba(10,26,46,0.28);">
          <!-- Barra gradiente superior -->
          <tr>
            <td style="height:5px;background:linear-gradient(90deg,#059669 0%,#0a1a2e 55%,#c6a43f 100%);background-color:#059669;font-size:0;line-height:0;">&nbsp;</td>
          </tr>
          <tr>
            <td style="padding:28px 32px 8px 32px;">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0">
                <tr>
                  <td align="center" style="padding-bottom:18px;border-bottom:1px solid #e5e7eb;">
                    <span style="display:inline-block;font-size:22px;font-weight:800;letter-spacing:-0.02em;background:linear-gradient(135deg,#059669 0%,#0a1a2e 70%,#c6a43f 100%);-webkit-background-clip:text;background-clip:text;color:#059669;">
                      ViabilizA<span style="color:#c6a43f;">+</span> África
                    </span>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <!-- Corpo -->
          <tr>
            <td style="padding:24px 32px 8px 32px;color:#374151;font-size:15px;line-height:1.65;">
              <p style="margin:0 0 16px 0;font-size:16px;color:#111827;">
                {greeting} <strong>{safe_name}</strong>,
              </p>
              <p style="margin:0 0 14px 0;">
                {_esc(thank_you)} {_esc(intro)}
              </p>
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 18px 0;background:linear-gradient(135deg,#fffbeb 0%,#fef3c7 100%);background-color:#fffbeb;border-radius:12px;border:1px solid #fde68a;">
                <tr>
                  <td style="padding:12px 14px;">
                    <table role="presentation" cellspacing="0" cellpadding="0" border="0">
                      <tr>
                        <td style="vertical-align:top;padding-right:10px;">
                          <img src="{ICON_LOCK}" width="18" height="18" alt="" style="display:block;border:0;"/>
                        </td>
                        <td style="font-size:13px;color:#92400e;line-height:1.5;">
                          {_esc(warn_txt)}
                        </td>
                      </tr>
                    </table>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <!-- OTP -->
          <tr>
            <td align="center" style="padding:8px 32px 28px 32px;">
              <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:0 auto;">
                <tr>
                  <td align="center" style="padding-bottom:10px;">
                    <img src="{ICON_MAIL}" width="22" height="22" alt="" style="display:inline-block;border:0;vertical-align:middle;opacity:0.9;"/>
                    <span style="display:inline-block;margin-left:8px;font-size:12px;font-weight:600;letter-spacing:0.12em;text-transform:uppercase;color:#6b7280;vertical-align:middle;">
                      {_esc(code_badge)}
                    </span>
                  </td>
                </tr>
                <tr>
                  <td align="center" style="border-radius:14px;background:linear-gradient(135deg,#0a1a2e 0%,#1a3a5c 55%,#059669 100%);background-color:#0a1a2e;padding:18px 36px;box-shadow:0 12px 28px -12px rgba(10,26,46,0.55);">
                    <span style="font-family:'Courier New',Consolas,monospace;font-size:32px;font-weight:800;letter-spacing:0.35em;color:#ffffff;text-shadow:0 1px 2px rgba(0,0,0,0.2);">
                      {digits}
                    </span>
                  </td>
                </tr>
                <tr>
                  <td align="center" style="padding-top:14px;font-size:13px;color:#6b7280;">
                    {expires_lbl}
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <!-- Rodapé -->
          <tr>
            <td style="padding:20px 32px 28px 32px;border-top:1px solid #e5e7eb;">
              <table role="presentation" cellspacing="0" cellpadding="0" border="0">
                <tr>
                  <td style="vertical-align:top;padding-right:10px;">
                    <img src="{ICON_SHIELD}" width="20" height="20" alt="" style="display:block;border:0;"/>
                  </td>
                  <td style="font-size:14px;color:#4b5563;line-height:1.55;">
                    {_esc(regards)}<br/>
                    <strong style="color:#111827;">{_esc(team_lbl)}</strong>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <tr>
            <td style="height:4px;background:linear-gradient(90deg,#c6a43f 0%,#059669 50%,#0a1a2e 100%);background-color:#059669;font-size:0;line-height:0;">&nbsp;</td>
          </tr>
        </table>
        <p style="margin:18px 0 0 0;font-size:11px;color:#9ca3af;text-align:center;max-width:520px;">
          {_esc(footer_note)}
        </p>
      </td>
    </tr>
  </table>
</body>
</html>"""

    return text_body, html_body


def render_password_reset_email(
    *,
    full_name: str,
    reset_url: str,
    expires_hours: int,
    lang: str = "pt",
) -> tuple[str, str]:
    """Retorna (text/plain, text/html) para email de recuperação de palavra-passe (PT/EN/FR)."""
    norm_lang = normalize_report_lang(lang)

    default_name = {"pt": "Utilizador", "en": "User", "fr": "Utilisateur"}[norm_lang]
    raw_name = full_name.strip() or default_name
    safe_name = _esc(raw_name)
    safe_url = _esc(reset_url)
    logo_html = _brand_logo_html(max_width=200)

    copy_map = {
        "pt": {
            "html_lang": "pt",
            "title": f"Recuperação de palavra-passe — {BRAND_NAME}",
            "heading": "Recuperação de palavra-passe",
            "subheading": "Pedido seguro para redefinir o acesso à sua conta",
            "greeting": "Olá",
            "body": f"Recebemos um pedido para redefinir a palavra-passe da sua conta <strong style=\"color:{COLOR_TEAL};\">{BRAND_NAME}</strong>. Clique no botão abaixo para escolher uma nova palavra-passe.",
            "notice": "Se não solicitou esta alteração, ignore este email. A sua palavra-passe <strong>permanece inalterada</strong>.",
            "cta": "Redefinir palavra-passe",
            "expires": f"Este link expira em <strong style=\"color:{COLOR_TEAL};\">{expires_hours} horas</strong>",
            "fallback": "Se o botão não funcionar, copie e cole este endereço no browser:",
            "regards": "Cumprimentos,",
            "team": f"Equipa {BRAND_NAME}",
            "footer": "Email automático de segurança. Por favor não responda a esta mensagem.",
            "text": (
                f"Olá {raw_name},\n\n"
                f"Recebemos um pedido para redefinir a palavra-passe da sua conta {BRAND_NAME}.\n\n"
                f"Aceda ao link seguro abaixo para escolher uma nova palavra-passe:\n\n"
                f"  {reset_url}\n\n"
                f"Este link expira em {expires_hours} horas.\n\n"
                f"Se não solicitou esta alteração, ignore este email — a sua palavra-passe permanece inalterada.\n\n"
                f"Cumprimentos,\n"
                f"Equipa {BRAND_NAME}\n"
            ),
        },
        "en": {
            "html_lang": "en",
            "title": f"Password recovery — {BRAND_NAME}",
            "heading": "Password recovery",
            "subheading": "Secure request to reset access to your account",
            "greeting": "Hello",
            "body": f"We received a request to reset the password for your <strong style=\"color:{COLOR_TEAL};\">{BRAND_NAME}</strong> account. Click the button below to choose a new password.",
            "notice": "If you did not request this change, ignore this email. Your password <strong>remains unchanged</strong>.",
            "cta": "Reset password",
            "expires": f"This link expires in <strong style=\"color:{COLOR_TEAL};\">{expires_hours} hours</strong>",
            "fallback": "If the button does not work, copy and paste this URL into your browser:",
            "regards": "Best regards,",
            "team": f"{BRAND_NAME} Team",
            "footer": "Automated security email. Please do not reply to this message.",
            "text": (
                f"Hello {raw_name},\n\n"
                f"We received a request to reset the password for your {BRAND_NAME} account.\n\n"
                f"Use the secure link below to choose a new password:\n\n"
                f"  {reset_url}\n\n"
                f"This link expires in {expires_hours} hours.\n\n"
                f"If you did not request this change, ignore this email — your password remains unchanged.\n\n"
                f"Best regards,\n"
                f"{BRAND_NAME} Team\n"
            ),
        },
        "fr": {
            "html_lang": "fr",
            "title": f"Récupération du mot de passe — {BRAND_NAME}",
            "heading": "Récupération du mot de passe",
            "subheading": "Demande sécurisée pour réinitialiser l'accès à votre compte",
            "greeting": "Bonjour",
            "body": f"Nous avons reçu une demande de réinitialisation du mot de passe de votre compte <strong style=\"color:{COLOR_TEAL};\">{BRAND_NAME}</strong>. Cliquez sur le bouton ci-dessous pour choisir un nouveau mot de passe.",
            "notice": "Si vous n'êtes pas à l'origine de cette demande, ignorez cet e-mail. Votre mot de passe <strong>reste inchangé</strong>.",
            "cta": "Réinitialiser le mot de passe",
            "expires": f"Ce lien expire dans <strong style=\"color:{COLOR_TEAL};\">{expires_hours} heures</strong>",
            "fallback": "Si le bouton ne fonctionne pas, copiez et collez cette adresse dans votre navigateur :",
            "regards": "Cordialement,",
            "team": f"L'équipe {BRAND_NAME}",
            "footer": "E-mail automatique de sécurité. Merci de ne pas répondre à ce message.",
            "text": (
                f"Bonjour {raw_name},\n\n"
                f"Nous avons reçu une demande de réinitialisation du mot de passe de votre compte {BRAND_NAME}.\n\n"
                f"Utilisez le lien sécurisé ci-dessous pour choisir un nouveau mot de passe :\n\n"
                f"  {reset_url}\n\n"
                f"Ce lien expire dans {expires_hours} heures.\n\n"
                f"Si vous n'êtes pas à l'origine de cette demande, ignorez cet e-mail — votre mot de passe reste inchangé.\n\n"
                f"Cordialement,\n"
                f"L'équipe {BRAND_NAME}\n"
            ),
        },
    }[norm_lang]

    text_body = copy_map["text"]

    html_body = f"""<!DOCTYPE html>
<html lang="{copy_map['html_lang']}">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <meta http-equiv="X-UA-Compatible" content="IE=edge"/>
  <title>{copy_map['title']}</title>
</head>
<body style="margin:0;padding:0;background-color:#eef4f6;font-family:'Segoe UI',Roboto,Arial,sans-serif;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background:linear-gradient(165deg,#e8f4f5 0%,#f4f7fa 48%,#eef6f8 100%);background-color:#eef4f6;padding:36px 16px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="max-width:560px;background:{COLOR_SURFACE};border-radius:20px;overflow:hidden;border:1px solid {COLOR_BORDER};box-shadow:0 22px 56px -28px rgba(1,22,54,0.35);">
          <!-- Barra gradiente superior -->
          <tr>
            <td style="height:6px;background:{GRADIENT_BAR};background-color:{COLOR_TEAL};font-size:0;line-height:0;">&nbsp;</td>
          </tr>
          <!-- Cabeçalho com logotipo -->
          <tr>
            <td align="center" style="padding:28px 36px 24px 36px;background:{GRADIENT_HEADER};background-color:{COLOR_NAVY};">
              <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:0 auto;background:{COLOR_SURFACE};border-radius:14px;box-shadow:0 10px 28px -12px rgba(0,0,0,0.35);">
                <tr>
                  <td align="center" style="padding:18px 28px 14px 28px;">
                    {logo_html}
                  </td>
                </tr>
              </table>
              <p style="margin:16px 0 0 0;font-size:13px;line-height:1.55;color:rgba(255,255,255,0.88);letter-spacing:0.02em;text-align:center;max-width:360px;">
                {BRAND_TAGLINE}
              </p>
            </td>
          </tr>
          <!-- Ícone + título -->
          <tr>
            <td align="center" style="padding:28px 36px 8px 36px;">
              <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:0 auto;">
                <tr>
                  <td align="center" style="width:52px;height:52px;border-radius:14px;background:{GRADIENT_CTA};background-color:{COLOR_TEAL};">
                    <img src="{ICON_KEY}" width="22" height="22" alt="" style="display:block;margin:15px auto;border:0;"/>
                  </td>
                </tr>
              </table>
              <p style="margin:18px 0 0 0;font-size:22px;font-weight:800;color:{COLOR_TEXT};letter-spacing:-0.02em;text-align:center;">
                {copy_map['heading']}
              </p>
              <p style="margin:8px 0 0 0;font-size:14px;color:{COLOR_MUTED};text-align:center;line-height:1.55;">
                {copy_map['subheading']}
              </p>
            </td>
          </tr>
          <!-- Corpo -->
          <tr>
            <td style="padding:20px 36px 8px 36px;color:#374151;font-size:15px;line-height:1.7;">
              <p style="margin:0 0 14px 0;font-size:16px;color:{COLOR_TEXT};">
                {copy_map['greeting']} <strong>{safe_name}</strong>,
              </p>
              <p style="margin:0 0 18px 0;">
                {copy_map['body']}
              </p>
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 22px 0;background:linear-gradient(135deg,#fff8eb 0%,#fff4d6 100%);background-color:#fff8eb;border-radius:12px;border:1px solid #fde68a;">
                <tr>
                  <td style="padding:14px 16px;">
                    <table role="presentation" cellspacing="0" cellpadding="0" border="0">
                      <tr>
                        <td style="vertical-align:top;padding-right:10px;">
                          <img src="{ICON_LOCK}" width="18" height="18" alt="" style="display:block;border:0;"/>
                        </td>
                        <td style="font-size:13px;color:#92400e;line-height:1.55;">
                          {copy_map['notice']}
                        </td>
                      </tr>
                    </table>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <!-- CTA -->
          <tr>
            <td align="center" style="padding:8px 36px 24px 36px;">
              <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:0 auto;">
                <tr>
                  <td align="center" bgcolor="{COLOR_TEAL}" style="border-radius:12px;background:{GRADIENT_CTA};background-color:{COLOR_TEAL};box-shadow:0 14px 32px -14px rgba(1,22,54,0.55);">
                    <a href="{safe_url}" target="_blank" style="display:inline-block;padding:16px 36px;font-size:16px;font-weight:700;color:#ffffff;text-decoration:none;border-radius:12px;letter-spacing:0.01em;">
                      {copy_map['cta']}
                    </a>
                  </td>
                </tr>
              </table>
              <p style="margin:18px 0 0 0;font-size:13px;color:{COLOR_MUTED};text-align:center;line-height:1.55;">
                {copy_map['expires']}
              </p>
            </td>
          </tr>
          <!-- Link alternativo -->
          <tr>
            <td style="padding:0 36px 24px 36px;">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background:#f9fafb;border-radius:10px;border:1px solid {COLOR_BORDER};">
                <tr>
                  <td style="padding:14px 16px;font-size:12px;color:{COLOR_MUTED};line-height:1.6;text-align:center;">
                    {copy_map['fallback']}<br/>
                    <a href="{safe_url}" style="color:{COLOR_TEAL};word-break:break-all;text-decoration:underline;">{safe_url}</a>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <!-- Rodapé -->
          <tr>
            <td style="padding:22px 36px 28px 36px;border-top:1px solid {COLOR_BORDER};">
              <table role="presentation" cellspacing="0" cellpadding="0" border="0">
                <tr>
                  <td style="vertical-align:top;padding-right:10px;">
                    <img src="{ICON_SHIELD}" width="20" height="20" alt="" style="display:block;border:0;"/>
                  </td>
                  <td style="font-size:14px;color:#4b5563;line-height:1.55;">
                    {copy_map['regards']}<br/>
                    <strong style="color:{COLOR_TEXT};">{copy_map['team']}</strong>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <tr>
            <td style="height:5px;background:{GRADIENT_BAR};background-color:{COLOR_TEAL};font-size:0;line-height:0;">&nbsp;</td>
          </tr>
        </table>
        <p style="margin:20px 0 0 0;font-size:11px;color:#9ca3af;text-align:center;max-width:560px;line-height:1.5;">
          {copy_map['footer']}
        </p>
      </td>
    </tr>
  </table>
</body>
</html>"""

    return text_body, html_body


def render_marketing_campaign_email(
    *,
    full_name: str,
    subject: str,
    body_text: str,
    cta_label: str | None = None,
    cta_url: str | None = None,
    lang: str = "pt",
) -> tuple[str, str]:
    """Retorna (text/plain, text/html) para campanhas de Marketing & Relações Institucionais / Summit 2028."""
    norm_lang = normalize_report_lang(lang)

    default_name = {"pt": "Parceiro(a)", "en": "Partner", "fr": "Partenaire"}[norm_lang]
    raw_name = (full_name or "").strip() or default_name
    safe_name = _esc(raw_name)
    safe_subject = _esc(subject.strip() or BRAND_NAME)
    logo_html = _brand_logo_html(max_width=190)

    copy_map = {
        "pt": {
            "html_lang": "pt",
            "badge": "COMUNICAÇÃO INSTITUCIONAL · VIABILIZA+ ÁFRICA",
            "greeting": "Exmo(a).",
            "regards": "Com os melhores cumprimentos,",
            "team": "Direcção de Marketing & Relações Institucionais · ViabilizA+ África",
            "footer": "ViabilizA+ África · Estudos de Viabilidade, Market Intelligence & Summit 2028 · www.viabiliza-africa.com",
        },
        "en": {
            "html_lang": "en",
            "badge": "INSTITUTIONAL RELATIONS · VIABILIZA+ AFRICA",
            "greeting": "Dear",
            "regards": "Best regards,",
            "team": "Marketing & Institutional Relations · ViabilizA+ Africa",
            "footer": "ViabilizA+ Africa · Feasibility Studio, Market Intelligence & Summit 2028 · www.viabiliza-africa.com",
        },
        "fr": {
            "html_lang": "fr",
            "badge": "RELATIONS INSTITUTIONNELLES · VIABILIZA+ AFRIQUE",
            "greeting": "Cher(ère)",
            "regards": "Cordialement,",
            "team": "Direction Marketing & Relations Institutionnelles · ViabilizA+ Afrique",
            "footer": "ViabilizA+ Afrique · Études de Faisabilité, Market Intelligence & Summit 2028 · www.viabiliza-africa.com",
        },
    }[norm_lang]

    clean_paragraphs = [p.strip() for p in (body_text or "").split("\n\n") if p.strip()]
    if not clean_paragraphs and body_text:
        clean_paragraphs = [body_text.strip()]
    html_paragraphs = "".join(
        f'<p style="margin:0 0 14px 0;color:#374151;font-size:15px;line-height:1.68;">{_esc(p).replace(chr(10), "<br/>")}</p>'
        for p in clean_paragraphs
    )

    cta_block_html = ""
    cta_block_text = ""
    if cta_label and cta_url and cta_url.strip().startswith(("http://", "https://")):
        safe_cta_lbl = _esc(cta_label.strip())
        safe_cta_url = _esc(cta_url.strip())
        cta_block_html = f"""
          <tr>
            <td align="center" style="padding:8px 36px 24px 36px;">
              <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:0 auto;">
                <tr>
                  <td align="center" bgcolor="{COLOR_TEAL}" style="border-radius:12px;background:{GRADIENT_CTA};background-color:{COLOR_TEAL};">
                    <a href="{safe_cta_url}" target="_blank" style="display:inline-block;padding:15px 34px;font-size:15px;font-weight:700;color:#ffffff;text-decoration:none;border-radius:12px;">
                      {safe_cta_lbl}
                    </a>
                  </td>
                </tr>
              </table>
            </td>
          </tr>"""
        cta_block_text = f"\n\n{cta_label.strip()}: {cta_url.strip()}"

    text_body = (
        f"{copy_map['greeting']} {raw_name},\n\n"
        f"{body_text.strip()}"
        f"{cta_block_text}\n\n"
        f"{copy_map['regards']}\n"
        f"{copy_map['team']}\n"
    )

    html_body = f"""<!DOCTYPE html>
<html lang="{copy_map['html_lang']}">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>{safe_subject}</title>
</head>
<body style="margin:0;padding:0;background-color:#eef4f6;font-family:'Segoe UI',Roboto,Arial,sans-serif;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color:#eef4f6;padding:32px 16px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="max-width:600px;background:{COLOR_SURFACE};border-radius:20px;overflow:hidden;border:1px solid {COLOR_BORDER};">
          <tr><td style="height:6px;background:{GRADIENT_BAR};background-color:{COLOR_TEAL};font-size:0;line-height:0;">&nbsp;</td></tr>
          <tr>
            <td align="center" style="padding:26px 36px 20px 36px;background:{GRADIENT_HEADER};background-color:{COLOR_NAVY};">
              <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:0 auto;background:{COLOR_SURFACE};border-radius:12px;">
                <tr><td align="center" style="padding:14px 24px;">{logo_html}</td></tr>
              </table>
              <p style="margin:14px 0 0 0;font-size:11px;font-weight:700;letter-spacing:0.14em;color:#fbbf24;text-align:center;">
                {copy_map['badge']}
              </p>
            </td>
          </tr>
          <tr>
            <td style="padding:28px 36px 12px 36px;">
              <h1 style="margin:0 0 18px 0;font-size:21px;font-weight:800;color:{COLOR_TEXT};line-height:1.3;">
                {safe_subject}
              </h1>
              <p style="margin:0 0 14px 0;font-size:15.5px;color:{COLOR_TEXT};">
                {copy_map['greeting']} <strong>{safe_name}</strong>,
              </p>
              {html_paragraphs}
            </td>
          </tr>
          {cta_block_html}
          <tr>
            <td style="padding:20px 36px 26px 36px;border-top:1px solid {COLOR_BORDER};font-size:13.5px;color:#4b5563;line-height:1.55;">
              {copy_map['regards']}<br/>
              <strong style="color:{COLOR_TEXT};">{copy_map['team']}</strong>
            </td>
          </tr>
          <tr><td style="height:5px;background:{GRADIENT_BAR};background-color:{COLOR_TEAL};font-size:0;line-height:0;">&nbsp;</td></tr>
        </table>
        <p style="margin:18px 0 0 0;font-size:11px;color:#6b7280;text-align:center;max-width:600px;">
          {copy_map['footer']}
        </p>
      </td>
    </tr>
  </table>
</body>
</html>"""

    return text_body, html_body
