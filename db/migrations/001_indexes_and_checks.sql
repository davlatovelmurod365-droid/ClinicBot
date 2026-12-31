-- Tez-tez qidiriladigan ustunlar uchun indexlar.
CREATE INDEX idx_doctors_clinic ON public.doctors (clinic_id);
CREATE INDEX idx_patients_clinic_telegram ON public.patients (clinic_id, telegram_id);
CREATE INDEX idx_patient_results_clinic ON public.patient_results (clinic_id);
CREATE INDEX idx_patient_results_patient ON public.patient_results (patient_id);
CREATE INDEX idx_appointments_clinic_date ON public.appointments (clinic_id, appointment_date);
CREATE INDEX idx_appointments_patient ON public.appointments (patient_telegram_id, clinic_id);

-- Dasturda xato bo'lsa ham, bazaga noma'lum holat yozilmaydi.
ALTER TABLE public.appointments
    ADD CONSTRAINT ck_appointments_status
        CHECK (status IN ('pending', 'confirmed', 'completed', 'cancelled')),
    ADD CONSTRAINT ck_appointments_payment_status
        CHECK (payment_status IN ('unpaid', 'paid'));
ALTER TABLE public.payments
    ADD CONSTRAINT ck_payments_status CHECK (status IN ('pending', 'paid')),
    ADD CONSTRAINT ck_payments_amount CHECK (amount >= 0);

-- Qabuldagi shifokor aynan o'sha klinikaniki bo'lishini baza ham tekshiradi.
ALTER TABLE public.doctors
    ADD CONSTRAINT uq_doctors_id_clinic UNIQUE (id, clinic_id);
ALTER TABLE public.appointments
    ADD CONSTRAINT fk_appointments_doctor_clinic
        FOREIGN KEY (doctor_id, clinic_id)
        REFERENCES public.doctors (id, clinic_id);
