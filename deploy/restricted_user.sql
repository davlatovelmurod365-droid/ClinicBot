-- Panel va botlar uchun cheklangan baza foydalanuvchisi.
-- Ma'lumotni o'qiydi va yozadi, lekin jadvallarni o'zgartira yoki o'chira olmaydi.
-- Avval: python migrate.py apply BAZA_NOMI
CREATE ROLE clinicbot_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;

GRANT USAGE ON SCHEMA public TO clinicbot_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO clinicbot_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO clinicbot_app;
REVOKE INSERT, UPDATE, DELETE ON public.schema_migrations FROM clinicbot_app;

-- Keyingi migratsiyalarda qo'shiladigan jadvallar uchun
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO clinicbot_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO clinicbot_app;
