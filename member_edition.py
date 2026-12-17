"""Neutral member assets. This path never reads the historical Gufaca samples."""
from pathlib import Path
import re
from urllib.parse import urlsplit

import qrcode
from PIL import Image, ImageDraw, ImageOps


def normalize_input(args):
    for field, cap in {"name": 100, "company": 100, "subtitle": 110, "headline": 110,
                       "role": 90, "website": 145, "email": 120, "phone": 48, "city": 90}.items():
        value = getattr(args, field) or ""
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
            raise ValueError(f"--{field} : une seule ligne est permise.")
        value = value.strip()
        if len(value) > cap:
            raise ValueError(f"--{field} : {cap} caractères au maximum.")
        setattr(args, field, value)
    if not args.name or not args.company:
        raise ValueError("--name et --company sont nécessaires pour un membre.")
    if args.website:
        try:
            url = urlsplit(args.website)
            valid = (url.scheme == "https" and url.hostname and
                     re.fullmatch(r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", url.hostname) and
                     not url.username and not url.password and "@" not in url.netloc and
                     "\\" not in args.website and not any(c.isspace() for c in args.website) and
                     url.port in {None, 443})
        except ValueError:
            valid = False
        if not valid:
            raise ValueError("--website : utilisez une adresse HTTPS complète et publique, sans identifiant.")
    for field in ("photo", "logo"):
        path = getattr(args, field)
        if path:
            p = Path(path)
            if not p.is_file():
                raise ValueError(f"--{field} : fichier introuvable.")
            try:
                with Image.open(p) as im:
                    im.verify()
            except (OSError, ValueError, Image.DecompressionBombError):
                raise ValueError(f"--{field} : image illisible.") from None
    if not args.out_dir:
        raise ValueError("--out-dir : indiquez un nouveau dossier de sortie vide.")


def paste_asset(canvas, path, xy, box, *, round_photo=False):
    if not path:
        return
    with Image.open(path) as original:
        im = ImageOps.exif_transpose(original).convert("RGBA")
        if round_photo:
            im = ImageOps.fit(im, box, method=Image.Resampling.LANCZOS)
            mask = Image.new("L", box, 0)
            ImageDraw.Draw(mask).ellipse((0, 0, box[0] - 1, box[1] - 1), fill=255)
            canvas.paste(im, xy, mask)
        else:
            im.thumbnail(box, Image.Resampling.LANCZOS)
            canvas.paste(im, (xy[0] + (box[0] - im.width)//2, xy[1] + (box[1] - im.height)//2), im)


def text(draw, value, xy, font_builder, *, width, size, minimum, color, bold=False):
    if not value:
        return
    for scale in range(size, minimum - 1, -1):
        font = font_builder(scale, bold=bold)
        if font is not None and draw.textlength(value, font=font) <= width:
            draw.text(xy, value, font=font, fill=color, anchor="lt")
            return
    raise ValueError("Un champ ne tient pas dans le visuel. Raccourcissez le texte ou l’adresse.")


def draw_website(draw, website, xy, font_builder, *, width, size, minimum, color, bold=False):
    if not website:
        return
    try:
        text(draw, website, xy, font_builder, width=width, size=size, minimum=minimum,
             color=color, bold=bold)
        return
    except ValueError:
        pass
    # Preserve the full visible destination on two lines when a campaign URL does not fit.
    font = font_builder(minimum, bold=bold)
    for end in range(len(website) - 1, 0, -1):
        first, second = website[:end], website[end:]
        if max(draw.textlength(first, font=font), draw.textlength(second, font=font)) <= width:
            draw.text(xy, first, font=font, fill=color, anchor="lt")
            draw.text((xy[0], xy[1] + minimum + 9), second, font=font, fill=color, anchor="lt")
            return
    raise ValueError("L’adresse ne tient pas dans le visuel. Raccourcissez le lien.")


def make_member_qr(website, side):
    """Fit a sharp QR on a square without resampling its individual modules."""
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=1, border=4)
    qr.add_data(website)
    qr.make(fit=True)
    modules_with_border = qr.modules_count + 2 * qr.border
    scale = side // modules_with_border
    if scale < 1:
        raise ValueError("Le QR ne tient pas dans le format demandé.")
    modules = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    size = modules_with_border * scale
    pixels = modules.resize((size, size), Image.Resampling.NEAREST)
    canvas = Image.new("RGB", (side, side), "white")
    canvas.paste(pixels, ((side - size) // 2, (side - size) // 2))
    return canvas


def draw_flyer(args, font, palette, index, qr_image):
    fg, base, accent = palette
    im = Image.new("RGB", (2400, 2400), base)
    dr = ImageDraw.Draw(im)
    dr.rectangle((0, 0, 2400, 28), fill=accent)
    dr.text((126, 135), "RENCONTRE PROFESSIONNELLE", font=font(35, bold=True), fill=fg)
    dr.line((126, 235, 2274, 235), fill=accent, width=5)
    if args.logo:
        dr.rounded_rectangle((1792, 312, 2250, 600), radius=30, fill="white")
        paste_asset(im, args.logo, (1817, 337), (408, 238))
    text(dr, args.company, (126, 335), font, width=1520 if args.logo else 2145, size=128,
         minimum=48, color=fg, bold=True)
    text(dr, args.name, (126, 530), font, width=1510 if args.logo else 2145, size=82,
         minimum=40, color=fg)
    if index == 3:
        dr.rounded_rectangle((126, 760, 2274, 1196), radius=52, fill=accent)
        label = (19, 44, 34)
    else:
        dr.line((126, 752, 2274, 752), fill=accent, width=6)
        label = fg
    text(dr, args.role, (170, 825), font, width=1940, size=57, minimum=32, color=label, bold=True)
    text(dr, args.subtitle or args.headline, (170, 950), font, width=1940,
         size=62, minimum=35, color=label)
    if args.photo:
        paste_asset(im, args.photo, (1733, 1130), (490, 490), round_photo=True)
    contacts = [x for x in (args.email, args.phone, args.city) if x]
    if contacts or args.website:
        dr.rounded_rectangle((126, 1630, 2274, 2255), radius=48, fill="white")
    for row, value in enumerate(contacts):
        text(dr, value, (190, 1700 + row * 90), font, width=1510 if args.website else 1940,
             size=48, minimum=21, color="#15362c")
    draw_website(dr, args.website, (190, 1700 + len(contacts) * 90), font,
                 width=1510, size=48, minimum=21, color="#15362c", bold=True)
    if qr_image is not None:
        im.paste(qr_image, (1740, 1688))
    return im


def draw_banner(args, font, palette, index):
    fg, base, accent = palette
    im = Image.new("RGB", (1376, 768), base)
    dr = ImageDraw.Draw(im)
    dr.rectangle((0, 0, 1376, 15), fill=accent)
    left = 355 if args.photo else 82
    pad_right = 220 if args.logo else 0
    width = 1296 - left - pad_right
    if args.photo:
        paste_asset(im, args.photo, (67, 178), (224, 224), round_photo=True)
    if args.logo:
        dr.rounded_rectangle((1100, 109, 1300, 249), radius=18, fill="white")
        paste_asset(im, args.logo, (1114, 123), (172, 112))
    text(dr, args.company, (left, 145), font, width=width, size=69, minimum=18, color=fg, bold=True)
    text(dr, args.name, (left, 256), font, width=width, size=53, minimum=18, color=fg)
    dr.line((left, 353, 1300, 353), fill=accent, width=4 if index != 3 else 10)
    text(dr, args.role, (left, 386), font, width=1296-left, size=40, minimum=16, color=fg, bold=True)
    text(dr, args.headline or args.subtitle, (left, 476), font, width=1296-left,
         size=39, minimum=16, color=fg)
    draw_website(dr, args.website, (left, 619), font, width=1296-left, size=33, minimum=12, color=fg)
    return im


def save_texts(args, directory):
    field_list = (args.role, args.subtitle, args.city, args.email, args.phone, args.website)
    for lang, titles, label, check in (
        ("fr", ("Présentation", "Pitch à personnaliser", "Profil"), "Coordonnées et spécialité",
         "Précisez votre offre et vérifiez ces informations avant de les diffuser."),
        ("en", ("Introduction", "Pitch to personalize", "Member profile"), "Expertise and contact details",
         "Add your offer and verify these details before sharing."),
    ):
        for i, base in enumerate(("presentation_entreprise", "pitch_1_minute", "profil_membre")):
            # Description values are user-provided. Treat them as plain text, never auto-link markup.
            bullets = "\n".join("- " + re.sub(r"([\\`*_{}\[\]()<>#!|~])", r"\\\1", item)
                                for item in (args.name, args.company, *field_list) if item)
            p = directory / f"{base}_{lang}.md"
            p.write_text(f"# {titles[i]}\n\n{label}\n\n{bullets}\n\n{check}\n", encoding="utf-8")


def generate_member_edition(args, font):
    normalize_input(args)
    out = Path(args.out_dir)
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError("--out-dir doit être vide pour éviter de mélanger deux identités.")

    styles = (
        ("clair", ("#102e27", "#eef5f0", "#91c9af")),
        ("nuit", ("#f4faf6", "#102725", "#8fceb4")),
        ("sauge", ("#18362c", "#e2eee7", "#b4dcc6")),
    )
    # Generate before writing, so an oversized value cannot leave a partial identity pack.
    images = []
    poster_qr = make_member_qr(args.website, 486) if args.website else None
    standalone_qr = make_member_qr(args.website, 600) if args.website else None
    for index, (key, palette) in enumerate(styles, 1):
        flyer = draw_flyer(args, font, palette, index, poster_qr)
        banner = draw_banner(args, font, palette, index)
        thumb = ImageOps.pad(banner, (300, 180), method=Image.Resampling.LANCZOS, color=palette[1])
        images.append((key, flyer, banner, thumb))
    out.mkdir(parents=True, exist_ok=True)
    for key, flyer, banner, thumb in images:
        flyer.save(out / f"affiche-{key}.png", dpi=(300, 300))
        flyer.save(out / f"affiche-{key}.jpg", quality=94, dpi=(300, 300))
        banner.save(out / f"banniere-{key}-HD.jpg", quality=94)
        thumb.save(out / f"banniere-{key}-300x180.jpg", quality=94)
    if standalone_qr is not None:
        standalone_qr.save(out / "qr-site.png", dpi=(300, 300))
    save_texts(args, out)
    print(f"Fichiers du membre : {out}. Vérifiez les coordonnées et le QR avant diffusion.")
