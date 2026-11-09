"""
TIG Recruitment Screening - 4-Dimension Scoring Evaluator Engine
Kode Referensi RFC: SPEC-TIG-2026-RECRUIT-01
Doktrin: Anti-Slop, Pure Mathematical Precision, Zero Auto-Reject, Privacy Isolation
"""

from __future__ import annotations
import math
import os
import re
from typing import Any, Dict, List, Optional, Set, Tuple

from .campus_matcher import clean_text, fuzzy_similarity, resolve_campus_tier
from .schemas import (
    CandidateFormSubmission,
    CandidatePreference,
    CandidateProjectPortfolio,
    CandidateScoreDossier,
    CampusTierLevel,
    EducationHistory,
    EducationLevel,
    JobPositionRequirement,
    LanguageCertification,
    LanguageTestType,
    MultiPositionProgramDossier,
    PositionOptionScore,
    QuarantinedPersonalInfo,
    RecruitmentStage,
    SubScoreDetail,
    VisualScoreBand,
    WorkModel,
)

# Integrasi opsional remote TypeSafe SDK / Jev Client (jika terpasang di runtime)
try:
    from typesafe_sdk import AsyncTypeSafeClient  # type: ignore
    HAS_TYPESAFE_SDK = True
except ImportError:
    HAS_TYPESAFE_SDK = False


# ============================================================================
# 1. HIERARKI PENDIDIKAN & RUMPUN JURUSAN KANONIKAL
# ============================================================================

EDUCATION_DEGREE_RANK: dict[EducationLevel, int] = {
    EducationLevel.SMA_SMK: 1,
    EducationLevel.D3: 2,
    EducationLevel.D4_S1: 3,
    EducationLevel.S2: 4,
    EducationLevel.S3: 5,
    EducationLevel.ALL: 0,
}

COGNATE_MAJOR_CLUSTERS: list[set[str]] = [
    {
        "teknik informatika", "informatika", "ilmu komputer", "computer science",
        "sistem informasi", "teknologi informasi", "rekayasa perangkat lunak",
        "software engineering", "teknik komputer", "computer engineering",
        "sains data", "data science", "sistem dan teknologi informasi"
    },
    {
        "manajemen", "manajemen bisnis", "administrasi bisnis", "bisnis digital",
        "ekonomi", "akuntansi", "keuangan", "ilmu ekonomi"
    },
    {
        "teknik elektro", "teknik telekomunikasi", "teknik mekatronika",
        "teknik biomedis", "teknik kontrol"
    },
    {
        "desain komunikasi visual", "dkv", "desain grafis", "multimedia",
        "desain produk", "interaksi desain", "ui ux design"
    },
    {
        "psikologi", "manajemen sdm", "human resource management"
    }
]

JABODETABEK_REGIONS: set[str] = {
    "jakarta", "jakarta selatan", "jakarta pusat", "jakarta barat",
    "jakarta timur", "jakarta utara", "dki jakarta", "bogor", "kota bogor",
    "kabupaten bogor", "depok", "kota depok", "tangerang", "kota tangerang",
    "tangerang selatan", "kabupaten tangerang", "bekasi", "kota bekasi",
    "kabupaten bekasi", "bodetabek", "jabodetabek"
}


# ============================================================================
# 2. SUB-DIMENSION COMPUTATION LOGIC
# ============================================================================

def compute_skills_score(
    candidate_skills: List[str],
    candidate_languages: List[LanguageCertification],
    position: JobPositionRequirement
) -> float:
    """
    Dimensi 1: Keahlian & Kompetensi (s1).
    Formula RFC Bab 3.2:
    s1 = lambda_skill * s_{1,skill} + lambda_lang * s_{1,lang}
    """
    clean_cand_skills = [clean_text(s) for s in candidate_skills if s.strip()]
    clean_req_competencies = [clean_text(c) for c in position.key_competencies if c.strip()]

    if not clean_req_competencies:
        s1_skill = 100.0
    elif not clean_cand_skills:
        s1_skill = 0.0
    else:
        matched_count = 0
        semantic_sim_sum = 0.0

        for req in clean_req_competencies:
            best_sim = 0.0
            is_matched = False
            for cand in clean_cand_skills:
                if cand == req or req in cand or cand in req:
                    is_matched = True
                    best_sim = 1.0
                    break
                sim = fuzzy_similarity(cand, req)
                if sim > best_sim:
                    best_sim = sim
                if sim >= 0.85:
                    is_matched = True

            if is_matched:
                matched_count += 1
            semantic_sim_sum += best_sim

        intersection_ratio = matched_count / len(clean_req_competencies)
        semantic_sim_ratio = semantic_sim_sum / len(clean_req_competencies)

        # Parameter penyeimbang mu = 0.5 sesuai RFC Bab 3.2
        mu = 0.5
        s1_skill = 100.0 * (mu * intersection_ratio + (1.0 - mu) * semantic_sim_ratio)
        s1_skill = max(0.0, min(100.0, s1_skill))

    # 2. Komponen Kemampuan Bahasa Asing (s_{1,lang})
    has_language_certs = len(candidate_languages) > 0
    requires_language = any(
        "bahasa" in q.lower() or "english" in q.lower() or "toefl" in q.lower() or "ielts" in q.lower()
        for q in position.key_qualifications
    )

    if not has_language_certs:
        if requires_language:
            s1_lang = 50.0
            lambda_skill = 0.80
            lambda_lang = 0.20
        else:
            s1_lang = 100.0
            lambda_skill = 1.00
            lambda_lang = 0.00
    else:
        lambda_skill = 0.80
        lambda_lang = 0.20
        cert_scores = []
        for cert in candidate_languages:
            t = cert.score

            if cert.test_type == LanguageTestType.TOEFL_ITP:
                t_min, t_target = 450.0, 550.0
            elif cert.test_type == LanguageTestType.TOEFL_IBT:
                t_min, t_target = 45.0, 85.0
            elif cert.test_type == LanguageTestType.IELTS:
                t_min, t_target = 5.0, 7.0
            elif cert.test_type == LanguageTestType.TOEIC:
                t_min, t_target = 550.0, 800.0
            else:
                t_min, t_target = 50.0, 80.0

            if t >= t_target:
                score_val = 100.0
            elif t >= t_min:
                score_val = 70.0 + 30.0 * ((t - t_min) / (t_target - t_min))
            elif t > 0:
                score_val = max(30.0, 70.0 * (t / t_min))
            else:
                score_val = 30.0
            cert_scores.append(score_val)

        s1_lang = max(cert_scores) if cert_scores else 50.0

    s1_total = lambda_skill * s1_skill + lambda_lang * s1_lang
    return max(0.0, min(100.0, s1_total))


def compute_experience_score(
    submission: CandidateFormSubmission,
    position: JobPositionRequirement
) -> float:
    """
    Dimensi 2: Pengalaman Kerja (s2).
    Mendukung dua jalur resmi: Jalur Profesional Berpengalaman vs Jalur Fresh Graduate.
    """
    # Jalur 2: Fresh Graduate (Junior Track)
    # RFC Bab 3.3: Kandidat lulusan baru yang melamar lowongan junior dinilai berbasis
    # potensi, portofolio proyek, dan organisasi, tanpa dipenalti akibat 0 bulan pengalaman kerja.
    is_fresh_grad_track = (
        submission.is_fresh_graduate
        or (position.required_experience_months == 0 and len(submission.experiences) == 0)
    )

    if is_fresh_grad_track:
        portfolios = submission.portfolios
        if not portfolios:
            return 60.0

        portfolio_scores = []
        for p in portfolios:
            item_score = 0.50
            if p.technologies_used and len(p.technologies_used) >= 2:
                item_score += 0.25
            if p.project_url and p.project_url.strip():
                item_score += 0.15
            if len(p.role_description) >= 20:
                item_score += 0.10
            portfolio_scores.append(min(1.0, item_score))

        score_portfolio = max(portfolio_scores) if portfolio_scores else 0.50

        req_tech = [clean_text(c) for c in position.key_competencies]
        tech_matched = 0
        all_cand_tech = set()
        for p in portfolios:
            for t in p.technologies_used:
                all_cand_tech.add(clean_text(t))

        if req_tech:
            for req in req_tech:
                if any(req in t or t in req for t in all_cand_tech):
                    tech_matched += 1
            score_academic_projects = min(1.0, max(0.5, tech_matched / len(req_tech)))
        else:
            score_academic_projects = 0.85

        has_leadership = any(
            any(k in p.role_description.lower() for k in ["lead", "ketua", "koordinator", "head", "founder", "manager"])
            for p in portfolios
        ) or any(
            any(k in e.job_title.lower() or k in e.job_scope_description.lower() for k in ["lead", "ketua", "koordinator", "head"])
            for e in submission.experiences
        )
        score_organization = 1.0 if has_leadership else 0.75

        s2_fresh = 100.0 * (
            0.45 * score_portfolio +
            0.35 * score_academic_projects +
            0.20 * score_organization
        )
        return max(0.0, min(100.0, s2_fresh))

    # Jalur 1: Profesional Berpengalaman (Experienced Track)
    total_months = sum(e.duration_months for e in submission.experiences)
    req_months = position.required_experience_months

    if req_months <= 0:
        phi_d = 1.0
    else:
        phi_d = min(1.0, total_months / float(req_months))

    clean_target_title = clean_text(position.position_title)
    relevant_roles = 0
    detailed_scope_count = 0

    for exp in submission.experiences:
        clean_cand_title = clean_text(exp.job_title)
        if clean_cand_title == clean_target_title or clean_target_title in clean_cand_title or clean_cand_title in clean_target_title:
            relevant_roles += 1
        elif fuzzy_similarity(clean_cand_title, clean_target_title) >= 0.70:
            relevant_roles += 1

        if len(exp.job_scope_description) >= 30:
            detailed_scope_count += 1

    r_domain = min(1.0, max(0.40, (relevant_roles / max(1, len(submission.experiences))) if submission.experiences else 0.0))
    i_scope = min(1.0, max(0.50, (detailed_scope_count / max(1, len(submission.experiences))) if submission.experiences else 0.0))

    s2_exp = 100.0 * (0.40 * phi_d + 0.35 * r_domain + 0.25 * i_scope)
    return max(0.0, min(100.0, s2_exp))


def are_majors_cognate(major_a: str, major_b: str) -> bool:
    """Mengecek apakah dua jurusan berada dalam satu rumpun serumpun."""
    clean_a = clean_text(major_a)
    clean_b = clean_text(major_b)
    for cluster in COGNATE_MAJOR_CLUSTERS:
        has_a = any(m in clean_a or clean_a in m for m in cluster)
        has_b = any(m in clean_b or clean_b in m for m in cluster)
        if has_a and has_b:
            return True
    return False


def compute_education_score(
    education: EducationHistory,
    position: JobPositionRequirement,
    campus_score: int
) -> float:
    """
    Dimensi 3: Pendidikan & IPK (s3).
    Formula RFC Bab 3.4:
    s3 = beta_deg * s_{3,deg} + beta_gpa * s_{3,gpa} + beta_major * s_{3,major} + beta_campus * s_{3,campus}
    """
    # 1. Alokasi Bobot Beta (Invarian Netralitas jika tier kosong atau program vacancy)
    is_neutralized = position.is_program_vacancy or position.campus_tiers.is_empty()
    if is_neutralized:
        beta_deg = 0.30
        beta_gpa = 0.40
        beta_major = 0.30
        beta_campus = 0.00
    else:
        beta_deg = 0.25
        beta_gpa = 0.30
        beta_major = 0.25
        beta_campus = 0.20

    # 2. Skor Jenjang Pendidikan (s_{3,deg})
    cand_rank = EDUCATION_DEGREE_RANK.get(education.degree_level, 3)
    req_rank = EDUCATION_DEGREE_RANK.get(position.required_education_level, 3)

    if position.required_education_level == EducationLevel.ALL:
        s3_deg = 90.0
    elif cand_rank > req_rank:
        s3_deg = 100.0
    elif cand_rank == req_rank:
        s3_deg = 90.0
    else:
        s3_deg = 50.0

    # 3. Skor IPK (s_{3,gpa})
    gpa = education.gpa
    gpa_min = position.minimum_gpa

    if gpa >= 3.75:
        s3_gpa = 100.0
    elif gpa >= gpa_min:
        if 3.75 > gpa_min:
            s3_gpa = 85.0 + 15.0 * ((gpa - gpa_min) / (3.75 - gpa_min))
        else:
            s3_gpa = 100.0
    else:
        if gpa_min > 0:
            s3_gpa = 60.0 * (gpa / gpa_min)
        else:
            s3_gpa = 60.0

    # 4. Skor Relevansi Jurusan (s_{3,major})
    clean_cand_major = clean_text(education.major)
    if not position.recommended_majors:
        s3_major = 90.0
    else:
        clean_recommended = [clean_text(m) for m in position.recommended_majors]
        is_exact = any(clean_cand_major == rm or rm in clean_cand_major or clean_cand_major in rm for rm in clean_recommended)
        if is_exact:
            s3_major = 100.0
        elif any(are_majors_cognate(clean_cand_major, rm) for rm in clean_recommended):
            s3_major = 80.0
        elif any(fuzzy_similarity(clean_cand_major, rm) >= 0.70 for rm in clean_recommended):
            s3_major = 60.0
        else:
            s3_major = 40.0

    # 5. Skor Komponen Tier Kampus (s_{3,campus})
    s3_campus = float(campus_score)

    s3_total = (
        beta_deg * s3_deg +
        beta_gpa * s3_gpa +
        beta_major * s3_major +
        beta_campus * s3_campus
    )
    return max(0.0, min(100.0, s3_total))


def is_region_matched(loc_a: str, loc_b: str) -> Tuple[bool, bool]:
    """
    Mengecek kesamaan lokasi.
    Mengembalikan (is_exact_or_substring, is_commuter_agglomeration).
    """
    clean_a = clean_text(loc_a)
    clean_b = clean_text(loc_b)

    if clean_a == clean_b or clean_a in clean_b or clean_b in clean_a:
        return True, True

    is_a_jabodetabek = any(r in clean_a for r in JABODETABEK_REGIONS)
    is_b_jabodetabek = any(r in clean_b for r in JABODETABEK_REGIONS)

    if is_a_jabodetabek and is_b_jabodetabek:
        return False, True

    return False, False


def compute_preference_score(
    preference: CandidatePreference,
    position: JobPositionRequirement
) -> float:
    """
    Dimensi 4: Preferensi & Kondisi Kerja (s4).
    Formula RFC Bab 3.5:
    s4 = 0.40 * s_{4,salary} + 0.35 * s_{4,domicile} + 0.25 * s_{4,reloc}
    """
    # 1. Kesesuaian Ekspektasi Gaji (s_{4,salary})
    sal_max = position.salary_bracket_max
    g_exp = preference.expected_salary

    if sal_max <= 0 or g_exp <= sal_max:
        s4_salary = 100.0
    else:
        over_ratio = (g_exp - sal_max) / sal_max
        s4_salary = max(20.0, 100.0 - 100.0 * over_ratio)

    # 2. Kesesuaian Domisili (s_{4,domicile})
    if position.work_model == WorkModel.REMOTE:
        s4_domicile = 100.0
        s4_reloc = 100.0
    else:
        is_exact, is_commuter = is_region_matched(preference.current_domicile, position.work_location)
        if is_exact:
            s4_domicile = 100.0
            s4_reloc = 100.0
        elif is_commuter:
            s4_domicile = 85.0
            s4_reloc = 100.0 if preference.willing_to_relocate else 75.0
        else:
            s4_domicile = 50.0
            s4_reloc = 100.0 if preference.willing_to_relocate else 30.0

    s4_total = 0.40 * s4_salary + 0.35 * s4_domicile + 0.25 * s4_reloc
    return max(0.0, min(100.0, s4_total))


# ============================================================================
# 3. SYNTHESIS OF EXECUTIVE DOSSIER (STRENGTHS & GAPS)
# ============================================================================

def synthesize_dossier_text(
    sub_scores: SubScoreDetail,
    final_score: int,
    submission: CandidateFormSubmission,
    position: JobPositionRequirement,
    campus_tier: CampusTierLevel
) -> Tuple[str, List[str], List[str]]:
    """Menghasilkan ringkasan eksekutif, kelebihan, dan kekurangan kandidat."""
    kelebihan: List[str] = []
    kekurangan: List[str] = []

    # Analisis Keahlian
    if sub_scores.score_skills >= 80.0:
        kelebihan.append("Penguasaan kompetensi teknis sangat selaras dengan kualifikasi jabatan.")
    elif sub_scores.score_skills >= 60.0:
        kelebihan.append("Memiliki fondasi keahlian teknis relevan yang memadai.")
    else:
        kekurangan.append("Terdapat kesenjangan pada beberapa kompetensi kunci yang dipersyaratkan.")

    # Analisis Pengalaman / Portofolio
    if submission.is_fresh_graduate:
        if sub_scores.score_experience >= 75.0:
            kelebihan.append("Portofolio proyek dan potensi akademik mendemonstrasikan kesiapan implementasi nyata.")
        else:
            kekurangan.append("Portofolio proyek teknis atau keterlibatan organisasi masih perlu diperdalam.")
    else:
        if sub_scores.score_experience >= 80.0:
            kelebihan.append("Rekam jejak pengalaman kerja sangat solid dengan cakupan tanggung jawab luas.")
        elif sub_scores.score_experience < 60.0:
            kekurangan.append("Durasi atau relevansi langsung pengalaman kerja sebelumnya masih di bawah ekspektasi.")

    # Analisis Pendidikan
    primary_edu = submission.educations[0]
    if primary_edu.gpa >= 3.50:
        kelebihan.append(f"Pencapaian akademik unggul dengan IPK {primary_edu.gpa:.2f} pada jurusan {primary_edu.major}.")
    elif primary_edu.gpa < position.minimum_gpa:
        kekurangan.append(f"Indeks Prestasi Kumulatif ({primary_edu.gpa:.2f}) berada di bawah standar minimum lowongan ({position.minimum_gpa:.2f}).")

    if campus_tier in (CampusTierLevel.TIER_1, CampusTierLevel.TIER_2):
        kelebihan.append(f"Latar belakang almamater terverifikasi dalam klaster unggulan ({campus_tier.value}).")

    # Analisis Preferensi & Remunerasi
    if sub_scores.score_preference >= 85.0:
        kelebihan.append("Ekspektasi kompensasi dan preferensi penempatan kerja sangat mendukung kesiapan operasional.")
    else:
        if submission.preference.expected_salary > position.salary_bracket_max:
            kekurangan.append("Ekspektasi gaji yang diajukan berada di atas batas anggaran maksimal posisi.")
        if not submission.preference.willing_to_relocate and position.work_model != WorkModel.REMOTE:
            kekurangan.append("Kandidat menyatakan keengganan untuk relokasi penempatan jika diperlukan.")

    # Fallback minimal agar invarian skema tidak kosong
    if not kelebihan:
        kelebihan.append("Kandidat melengkapi formulir pendaftaran secara sah dan siap diproses ke tahap reviu.")
    if not kekurangan:
        kekurangan.append("Tidak ditemukan kesenjangan kualifikasi mayor yang bersifat signifikan.")

    # Executive Summary Sintesis
    band_desc = "sangat tinggi" if final_score >= 80 else ("cukup baik" if final_score >= 50 else "terbatas")
    fresh_desc = "lulusan baru berpotensi" if submission.is_fresh_graduate else "profesional berpengalaman"
    summary = (
        f"Kandidat dinilai sebagai {fresh_desc} dengan tingkat keselarasan keseluruhan {band_desc} "
        f"(skor agregat {final_score}/100) terhadap posisi {position.position_title}. "
        f"Kandidat mencatatkan sub-skor keahlian {sub_scores.score_skills:.1f}, pengalaman {sub_scores.score_experience:.1f}, "
        f"pendidikan {sub_scores.score_education:.1f}, dan kondisi kerja {sub_scores.score_preference:.1f}."
    )

    return summary, kelebihan, kekurangan


# ============================================================================
# 4. PUBLIC EVALUATION ENGINE APIS
# ============================================================================

def evaluate_candidate(
    submission: CandidateFormSubmission,
    position: JobPositionRequirement
) -> CandidateScoreDossier:
    """
    Mengevaluasi kandidat terhadap suatu posisi menggunakan matriks 4 dimensi deterministik.
    
    Aksioma Sistem:
    - Zero Auto-Reject: Tahapan awal selalu RecruitmentStage.SELEKSI tanpa memandang skor.
    - Presisi Deterministik: Tidak menggunakan LLM untuk kalkulasi aritmatika bobot.
    """
    # 1. Resolusi Tier Kampus Pelamar
    primary_edu = submission.educations[0]
    campus_tier, campus_score = resolve_campus_tier(
        raw_campus_str=primary_edu.institution_name,
        tier_config=position.campus_tiers,
        is_program_vacancy=position.is_program_vacancy
    )

    # 2. Hitung 4 Sub-Skor
    s1 = compute_skills_score(submission.skills, submission.languages, position)
    s2 = compute_experience_score(submission, position)
    s3 = compute_education_score(primary_edu, position, campus_score)
    s4 = compute_preference_score(submission.preference, position)

    # 3. Agregasi Terbobot Deterministik S = sum(w_k * s_k)
    weights = position.weights
    raw_final_score = (
        weights.weight_skills * s1 +
        weights.weight_experience * s2 +
        weights.weight_education * s3 +
        weights.weight_preference * s4
    )
    final_score = max(0, min(100, int(round(raw_final_score))))

    # 4. Visual Band (Tinggi >= 80, Sedang 50-79, Rendah < 50)
    visual_band = CandidateScoreDossier.compute_visual_band(final_score)

    sub_scores = SubScoreDetail(
        score_skills=round(s1, 2),
        score_experience=round(s2, 2),
        score_education=round(s3, 2),
        score_preference=round(s4, 2)
    )

    # 5. Sintesis Ringkasan Eksekutif & Poin Evaluasi
    summary, kelebihan, kekurangan = synthesize_dossier_text(
        sub_scores=sub_scores,
        final_score=final_score,
        submission=submission,
        position=position,
        campus_tier=campus_tier
    )

    return CandidateScoreDossier(
        application_id=submission.application_id,
        vacancy_id=position.vacancy_id,
        final_score=final_score,
        visual_band=visual_band,
        sub_scores=sub_scores,
        resolved_campus_tier=campus_tier,
        executive_summary=summary,
        kelebihan=kelebihan,
        kekurangan=kekurangan,
        evaluation_stage=RecruitmentStage.SELEKSI  # Zero Auto-Reject Invariant
    )


def evaluate_multi_position(
    submission: CandidateFormSubmission,
    positions: List[JobPositionRequirement],
    unprocessed_position_ids: Optional[Set[str]] = None
) -> MultiPositionProgramDossier:
    """
    Evaluasi Program Multi-Posisi (Management Trainee / Multi-Track).
    
    Aturan Fallback 85% (RFC Bab 5.2):
    Jika posisi opsi tidak dievaluasi oleh engine, sistem deterministik menetapkan:
    S(P_unprocessed) = round(0.85 * S_primary) dengan flag is_fallback_score=True.
    """
    if not positions:
        raise ValueError("Daftar posisi lowongan untuk program multi-posisi tidak boleh kosong.")

    unprocessed_set = unprocessed_position_ids or set()

    # 1. Evaluasi Posisi Utama (Prioritas 1)
    primary_pos = positions[0]
    primary_dossier = evaluate_candidate(submission, primary_pos)
    primary_score = primary_dossier.final_score

    ranked_options: List[PositionOptionScore] = []

    # Opsi 1 (Posisi Utama)
    ranked_options.append(
        PositionOptionScore(
            position_title=primary_pos.position_title,
            score=primary_score,
            priority_level=1,
            is_fallback_score=False,
            brief_rationale=f"Evaluasi langsung model deterministik terhadap kualifikasi posisi utama {primary_pos.position_title}."
        )
    )

    # Opsi 2 dan seterusnya
    for idx, pos in enumerate(positions[1:], start=2):
        priority_lvl = min(2, idx)
        if pos.vacancy_id in unprocessed_set:
            fallback_score = max(0, min(100, int(round(0.85 * primary_score))))
            ranked_options.append(
                PositionOptionScore(
                    position_title=pos.position_title,
                    score=fallback_score,
                    priority_level=priority_lvl,
                    is_fallback_score=True,
                    brief_rationale=(
                        "[FALLBACK_85_PERCENT] Nilai dihasilkan secara deterministik 85% dari skor posisi utama "
                        "karena evaluasi model AI spesifik posisi ini tidak tersedia."
                    )
                )
            )
        else:
            evaluated_opt = evaluate_candidate(submission, pos)
            ranked_options.append(
                PositionOptionScore(
                    position_title=pos.position_title,
                    score=evaluated_opt.final_score,
                    priority_level=priority_lvl,
                    is_fallback_score=False,
                    brief_rationale=f"Evaluasi kualifikasi langsung terhadap posisi opsi {pos.position_title}."
                )
            )

    exec_summary = (
        f"Evaluasi multi-posisi untuk lamaran {submission.application_id}. "
        f"Posisi prioritas utama '{primary_pos.position_title}' meraih skor {primary_score} ({primary_dossier.visual_band.value}). "
        f"Total opsi posisi yang dinilai: {len(ranked_options)} posisi."
    )

    return MultiPositionProgramDossier(
        application_id=submission.application_id,
        program_id=primary_pos.vacancy_id,
        primary_position_title=primary_pos.position_title,
        primary_score=primary_score,
        primary_visual_band=primary_dossier.visual_band,
        ranked_options=ranked_options,
        option_scores=ranked_options,
        primary_dossier=primary_dossier,
        executive_summary=exec_summary
    )


def evaluate_multi_position_program(
    candidate: CandidateFormSubmission,
    options: List[Tuple[JobPositionRequirement, int]] | List[JobPositionRequirement],
    evaluate_all_ai: bool = True,
    unprocessed_position_ids: Optional[Set[str]] = None
) -> MultiPositionProgramDossier:
    """
    Adapter fungsi evaluasi program multi-posisi yang mendukung opsi berupa
    list tuple [(JobPositionRequirement, priority)] atau list JobPositionRequirement.
    """
    positions: List[JobPositionRequirement] = []
    unprocessed: Set[str] = set(unprocessed_position_ids or set())

    for item in options:
        if isinstance(item, tuple):
            pos, priority = item
            positions.append(pos)
            if not evaluate_all_ai and priority > 1:
                unprocessed.add(pos.vacancy_id)
        else:
            positions.append(item)

    return evaluate_multi_position(
        submission=candidate,
        positions=positions,
        unprocessed_position_ids=unprocessed
    )


class CandidateEvaluator:
    """
    Enterprise Candidate Evaluator Engine.
    Exposes high-performance deterministic scoring methods for single and multi-position vacancies.
    """
    @staticmethod
    def evaluate(submission: CandidateFormSubmission, position: JobPositionRequirement) -> CandidateScoreDossier:
        return evaluate_candidate(submission, position)

    @staticmethod
    def evaluate_multi(
        submission: CandidateFormSubmission,
        positions: List[JobPositionRequirement],
        unprocessed_position_ids: Optional[Set[str]] = None
    ) -> MultiPositionProgramDossier:
        return evaluate_multi_position(submission, positions, unprocessed_position_ids)

    @staticmethod
    def evaluate_program(
        candidate: CandidateFormSubmission,
        options: List[Tuple[JobPositionRequirement, int]] | List[JobPositionRequirement],
        evaluate_all_ai: bool = True
    ) -> MultiPositionProgramDossier:
        return evaluate_multi_position_program(candidate, options, evaluate_all_ai)


# ============================================================================
# 5. PRIVACY ISOLATION & PII QUARANTINE GATE
# ============================================================================

def quarantine_pii(submission_data: Dict[str, Any]) -> Tuple[QuarantinedPersonalInfo, Dict[str, Any]]:
    """
    Gerbang Karantina Informasi Pribadi (PII Isolation Gate) - RFC Bab 6.
    
    Memisahkan data sensitif terlarang (Nama, Usia/TTL, Gender, Agama, Kontak, Sosial Media)
    ke dalam objek QuarantinedPersonalInfo dan menjamin payload publik bebas 100% dari PII.
    """
    pii = QuarantinedPersonalInfo(
        candidate_id=str(submission_data.get("candidate_id", submission_data.get("application_id", "ANON"))),
        full_name=str(submission_data.get("full_name", "")),
        phone_number=str(submission_data.get("phone_number", "")),
        email_address=str(submission_data.get("email_address", "")),
        birth_date=submission_data.get("birth_date"),
        gender=submission_data.get("gender"),
        religion=submission_data.get("religion"),
        social_media_links=submission_data.get("social_media_links", [])
    )

    forbidden_keys = {
        "candidate_id", "full_name", "phone_number", "email_address",
        "birth_date", "age", "gender", "sex", "religion", "faith",
        "social_media_links", "linkedin_url", "instagram_url", "twitter_handle"
    }

    sanitized_payload = {
        k: v for k, v in submission_data.items() if k not in forbidden_keys
    }

    return pii, sanitized_payload
