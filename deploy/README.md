# ClinicBot'ni serverga qo'yish

Ubuntu yoki Debian serveri uchun. Bu sozlamalar hali haqiqiy serverda sinalmagan.

**Muhim:** botlar bir vaqtda faqat bitta joyda ishlashi kerak. Serverda yoqishdan oldin kompyuteringizdagi `main.py` ni to'xtating.

## 1. Dastur

```bash
sudo apt install python3-venv postgresql nginx git
sudo useradd --system --home /opt/clinicbot clinicbot
sudo git clone REPO_MANZILI /opt/clinicbot
cd /opt/clinicbot
sudo python3 -m venv .venv
sudo .venv/bin/pip install -r requirements.txt
sudo mkdir -p logs backups
sudo chown clinicbot logs backups
```

Python 3.12 yoki undan yangi bo'lishi kerak.

## 2. Sozlamalar

`.env.example` dan `.env` yarating:

- `SECRET_KEY`: yangi tasodifiy qiymat.
- `ENCRYPTION_KEY`: hozirgi bazani ko'chirsangiz, **aynan eski kalit**. Yangi kalit bilan bot tokenlari ochilmaydi.
- `SESSION_HTTPS_ONLY=true`: 5-qadamdagi https ishlagandan keyin.

```bash
sudo chown root:clinicbot .env
sudo chmod 640 .env
```

## 3. Baza

Jadvallar va o'zgarishlar baza egasi nomidan qo'llanadi (`.env` da vaqtincha uning logini turadi):

```bash
psql -h localhost -U BAZA_EGASI -d BAZA_NOMI -f db/schema.sql   # faqat bo'sh baza uchun
.venv/bin/python migrate.py apply BAZA_NOMI
psql -h localhost -U BAZA_EGASI -d BAZA_NOMI -f deploy/restricted_user.sql
```

Keyin `psql` ichida `\password clinicbot_app` bilan parol qo'ying va `.env` da `DB_USER=clinicbot_app` hamda o'sha parolni yozing. Bu foydalanuvchi jadvallarni o'chira olmaydi.

## 4. Xizmatlar

```bash
sudo cp deploy/*.service deploy/*.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now clinicbot-panel clinicbot-bot clinicbot-backup.timer
systemctl status clinicbot-panel clinicbot-bot
```

Panel bitta jarayonda ishlashi kerak (`--workers` qo'shmang): kirish urinishlari hisobi shu jarayon xotirasida turadi.

## 5. Domen va https

`deploy/nginx.conf` dagi domenni almashtiring:

```bash
sudo cp deploy/nginx.conf /etc/nginx/sites-available/clinicbot
sudo ln -s /etc/nginx/sites-available/clinicbot /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d panel.example.uz
```

Keyin `.env` da `SESSION_HTTPS_ONLY=true` qiling va `sudo systemctl restart clinicbot-panel`.

## 6. Backup

Har kuni 02:30 da nusxa olinadi, oxirgi 14 tasi `backups` papkasida turadi. Server buzilsa ham yo'qolmasligi uchun nusxalarni boshqa xavfsiz joyga ham ko'chiring. Unda bemorlar ma'lumoti bor.

Windows kompyuterida kunlik nusxa uchun PowerShell'da, loyiha papkasida:

```powershell
schtasks /Create /TN "ClinicBot backup" /SC DAILY /ST 13:00 /TR "'$((Get-Command python).Source)' '$PWD\backup.py'"
```

## Yangilash

```bash
sudo systemctl start clinicbot-backup
sudo git pull
sudo .venv/bin/pip install -r requirements.txt
sudo .venv/bin/python migrate.py
sudo systemctl restart clinicbot-panel clinicbot-bot
```

`migrate.py` qo'llanmagan o'zgarishni ko'rsatsa, uni 3-qadamdagidek baza egasi nomidan qo'llang.
