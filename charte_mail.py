"""Habillage et envoi communs des deux mails, aux couleurs d'EasyList : reflet holo pastel, boutons presque noirs, prix sur étiquette jaune."""
import os, smtplib
from email.message import EmailMessage
from html import escape

ENCRE, DOUX, TRAIT, VERT = "#25222f", "#645f73", "#ebe7ef", "#13795b"
POLICE = "font-family:Onest,-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"
TITRES = "font-family:Unbounded,-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif;font-weight:800;letter-spacing:-.4px"

def compte(n, mots):
    """1 enchère, 2 enchères, 3 achats immédiats."""
    return f"{n} " + " ".join(m + "s" * (n > 1) for m in mots.split())

def pastille(texte, fond="#f3f0f6", couleur=ENCRE):
    return f'<span style="display:inline-block;background:{fond};color:{couleur};font-size:12px;font-weight:800;border-radius:6px;padding:2px 7px">{texte}</span>'

def carte(url, img, titre, prix, haut="", details="", fin=""):
    """titre, url et img viennent des annonces : échappés ici ; haut et details sont du HTML."""
    url = escape(url)
    fin = f'<div style="font-size:13px;font-weight:700;color:#8f4a00;margin-top:6px">⏰ {fin}</div>' if fin else ""
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-top:1.5px solid {TRAIT}"><tr>'
            f'<td width="92" valign="top" style="padding:16px 14px 16px 0"><a href="{url}"><img src="{escape(img)}" width="92" alt="" style="display:block;border-radius:7px"></a></td>'
            f'<td valign="top" style="padding:16px 0;{POLICE};font-size:14px;line-height:1.4;color:{DOUX}">{haut}'
            f'<div style="font-size:16px;line-height:1.25;font-weight:700;color:{ENCRE};margin:5px 0 8px">{escape(titre)}</div>'
            f'<span style="display:inline-block;background:#ffe27a;color:{ENCRE};{TITRES};font-size:18px;border-radius:8px;padding:4px 10px">{prix}</span>{details}{fin}'
            f'<div style="margin-top:12px"><a href="{url}" style="display:inline-block;background:{ENCRE};color:#fff;text-decoration:none;font-size:14px;font-weight:700;padding:9px 18px;border-radius:99px">Voir l\'annonce</a></div>'
            '</td></tr></table>')

def bloc(titre, cartes):
    return f'<h2 style="{TITRES};font-size:18px;color:{ENCRE};margin:28px 0 14px">{titre}</h2>' + "".join(cartes) if cartes else ""

def page(titre, resume, corps, pied=""):
    return (f'<div style="background:#fdfcfd;padding:12px;{POLICE};color:{ENCRE}"><div style="max-width:600px;margin:0 auto">'
            '<div style="background-color:#e3d7fc;background-image:linear-gradient(115deg,#ffd3e4,#ffe7c8 28%,#d3f3df 52%,#cfe6fb 75%,#e3d7fc);border-radius:18px;padding:22px 20px">'
            f'<div style="{TITRES};font-size:23px;line-height:1.15">{titre}</div><div style="font-size:15px;color:#575266;margin-top:8px">{resume}</div></div>'
            f'{corps}<p style="border-top:1.5px solid {TRAIT};margin:12px 0 0;padding-top:14px;font-size:12px;line-height:1.4;color:{DOUX}">{pied}'
            '<a href="https://clemtoon.github.io/pokemon-prices/" style="color:#6847b8;font-weight:700">Voir la cote des cartes</a></p></div></div>')

def envoyer(sujet, texte, html):
    """Par Gmail ; sans SMTP_USER, rien n'est envoyé."""
    if not os.environ.get("SMTP_USER"):
        return
    m = EmailMessage(); m["Subject"] = sujet
    m["From"], m["To"] = os.environ["SMTP_USER"], os.environ.get("MAIL_TO") or os.environ["SMTP_USER"]
    m.set_content(texte); m.add_alternative(html, subtype="html")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"]); s.send_message(m)
