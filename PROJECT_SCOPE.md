# Project scope and implementation alignment

**Project:** AI Resume Analysis for Skill Gap Detection & Career Recommendation  
**Application name:** SkillScope AI  
**Project ID:** 3305  
**Programme:** BCA, Semester V  
**Guide:** Mr. Anshuman

The implementation follows the submitted project report and approved abstract:

1. Accept one text-based resume in PDF or DOCX format and validate the file.
2. Extract and clean resume text, then identify education, experience, projects and skills.
3. Detect and normalise skills against the curated skill dictionary and its name variants.
4. Compare the candidate skill set with the curated dataset of fifteen job-role profiles.
5. Identify matched and missing skills and calculate skill coverage for gap analysis.
6. Score each role using weighted required-skill coverage; complete coverage is 100%. Use TF-IDF cosine similarity as a secondary signal to break ties in role ranking.
7. Display the skill profile, gap report and ranked career recommendations in Streamlit, with an optional downloadable report.

The implementation runs locally and does not require an external API key. The learning roadmap is curated per role, as described in the approved abstract. RAG, live job-portal integration, multilingual support and OCR for scanned image-only resumes remain outside the initial project scope, consistent with the report's stated limitations/future work.
