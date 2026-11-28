import random
from datetime import datetime, timezone, timedelta
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import hash_password
from app.models.user import User
from app.models.candidate import Candidate
from app.models.job_role import JobRole
from app.models.evaluation import Evaluation
from app.models.outreach import OutreachCampaign, OutreachMessage
from app.models.prediction import Prediction
from app.models.agent_log import AgentLog


CANDIDATE_DATA = [
    ("Rahul Sharma", "SDE-2", "Flipkart", ["Python", "Django", "PostgreSQL", "Redis", "Docker"], 4,
     "Bengaluru", "Led backend migration of Flipkart's catalog service from monolith to microservices, reducing p99 latency by 40%. Built real-time inventory sync using Kafka. Passionate about distributed systems and clean API design."),
    ("Priya Nair", "Senior Frontend Engineer", "Swiggy", ["React", "TypeScript", "Node.js", "GraphQL", "AWS"], 5,
     "Bengaluru", "Owned the Swiggy Instamart web frontend, improving FCP by 35% through SSR migration. Built design system components used across 3 product teams. Active open-source contributor to React ecosystem."),
    ("Aman Gupta", "Backend Engineer", "Razorpay", ["Go", "gRPC", "PostgreSQL", "Kafka", "Kubernetes"], 3,
     "Bengaluru", "Designed and built Razorpay's payment webhook delivery system handling 50k events/second with sub-100ms delivery SLA. Contributed to open-source gRPC middleware. Published 2 internal RFCs on reliability patterns."),
    ("Neha Joshi", "ML Engineer", "CRED", ["Python", "PyTorch", "Scikit-learn", "AWS SageMaker", "Spark"], 4,
     "Bengaluru", "Built CRED's credit risk scoring models, improving approval rate by 18% while reducing defaults. Developed feature pipeline processing 10M+ daily transactions. Published paper on tabular deep learning at RecSys 2023."),
    ("Vikram Singh", "DevOps Engineer", "Meesho", ["AWS", "Terraform", "Docker", "Kubernetes", "Prometheus"], 5,
     "Gurugram", "Architected Meesho's multi-region AWS infrastructure serving 150M+ users. Reduced infra costs by 30% through spot instance optimization. Implemented GitOps workflow reducing deployment time from 2h to 8min."),
    ("Deepa Krishnan", "Data Engineer", "Zepto", ["Python", "Spark", "Airflow", "dbt", "Snowflake"], 3,
     "Mumbai", "Built Zepto's real-time demand forecasting pipeline processing 2M daily orders. Designed data warehouse from scratch using dbt and Snowflake. Reduced data freshness SLA from 4h to 15min."),
    ("Karan Mehta", "Full Stack Engineer", "PhonePe", ["React", "Node.js", "MongoDB", "Redis", "Docker"], 4,
     "Bengaluru", "Built PhonePe's merchant onboarding portal handling 5000+ daily KYC submissions. Implemented WebSocket-based real-time transaction updates. Mentored 3 junior engineers through their first production launches."),
    ("Sneha Verma", "Android Engineer", "Ola", ["Kotlin", "Jetpack Compose", "Retrofit", "Dagger", "Firebase"], 4,
     "Bengaluru", "Led Ola's driver app rewrite in Kotlin, reducing crash rate by 60%. Implemented offline-first architecture for low-connectivity markets. App serves 1M+ active drivers daily."),
    ("Arjun Reddy", "Site Reliability Engineer", "Paytm", ["Python", "Go", "Kubernetes", "Prometheus", "Grafana"], 6,
     "Noida", "Maintained 99.99% uptime for Paytm's payment infrastructure during peak sale events (1B+ transactions). Built automated runbook execution reducing MTTR by 45%. Led on-call rotation for 20-person SRE team."),
    ("Ananya Iyer", "Product Designer", "Razorpay", ["Figma", "User Research", "Prototyping", "Design Systems", "Usability Testing"], 4,
     "Bengaluru", "Redesigned Razorpay Dashboard used by 500K+ merchants, improving task completion rate by 28%. Built and maintains component library with 200+ tokens. Conducted 40+ user research sessions to inform product strategy."),
    ("Rohan Kapoor", "Backend Engineer", "Zepto", ["Java", "Spring Boot", "Kafka", "MySQL", "AWS"], 3,
     "Mumbai", "Built Zepto's order management system handling 100K+ daily orders with sub-500ms response times. Designed event-driven architecture for order state transitions. Reduced DB query times by 70% through query optimization."),
    ("Pooja Bansal", "Data Scientist", "Meesho", ["Python", "R", "TensorFlow", "SQL", "Tableau"], 3,
     "Bengaluru", "Built recommendation engine increasing Meesho GMV by 12% through personalized product surfacing. Created A/B testing framework used by 15 product teams. Presented findings at PyCon India 2023."),
    ("Suresh Kumar", "Cloud Architect", "Infosys", ["AWS", "GCP", "Azure", "Terraform", "Python"], 8,
     "Chennai", "Led cloud migration of 200+ enterprise applications to AWS for Fortune 500 clients. Certified AWS Solutions Architect Professional and GCP Professional Cloud Architect. Built reusable IaC modules adopted across 50+ projects."),
    ("Ritu Agarwal", "Frontend Engineer", "CRED", ["Vue.js", "TypeScript", "CSS", "Webpack", "Jest"], 3,
     "Bengaluru", "Built CRED's bill payment interface processing ₹5000Cr monthly. Implemented micro-frontend architecture enabling independent team deployments. Reduced bundle size by 45% through code splitting and lazy loading."),
    ("Amit Patel", "Backend Engineer", "Swiggy", ["Python", "FastAPI", "PostgreSQL", "Celery", "Redis"], 4,
     "Bengaluru", "Designed Swiggy's restaurant availability engine serving 20M+ daily requests. Built async order processing pipeline with guaranteed delivery using Celery. Open-sourced a FastAPI rate limiting middleware with 800+ GitHub stars."),
    ("Priti Sharma", "iOS Engineer", "Flipkart", ["Swift", "SwiftUI", "CoreData", "XCTest", "Firebase"], 4,
     "Bengaluru", "Rebuilt Flipkart's iOS checkout flow, reducing cart abandonment by 22%. Implemented AR try-on feature for fashion category. App rated 4.6/5 with 10M+ downloads."),
    ("Dev Malhotra", "ML Platform Engineer", "PhonePe", ["Python", "Kubeflow", "MLflow", "TensorFlow", "Spark"], 5,
     "Bengaluru", "Built PhonePe's ML platform serving 200+ production models with 99.9% uptime. Reduced model deployment time from 3 days to 4 hours. Implemented feature store used by 30+ data scientists."),
    ("Kavya Reddy", "Security Engineer", "Razorpay", ["Python", "Go", "AWS", "Burp Suite", "OWASP"], 4,
     "Bengaluru", "Led security review of Razorpay's PCI DSS certification. Found and fixed critical IDOR vulnerability protecting 50M+ merchant accounts. Built automated security scanning pipeline integrated into CI/CD."),
    ("Nikhil Jain", "Platform Engineer", "Ola", ["Go", "Kubernetes", "Istio", "Envoy", "Prometheus"], 5,
     "Bengaluru", "Built Ola's service mesh infrastructure handling 100K RPS across 300+ microservices. Reduced inter-service latency by 30% through smart traffic shaping. Led adoption of chaos engineering practices."),
    ("Tanya Singh", "Backend Engineer", "Zepto", ["Node.js", "TypeScript", "MongoDB", "Redis", "Docker"], 2,
     "Mumbai", "Built Zepto's hyperlocal search service enabling 10-minute delivery promises. Implemented geospatial indexing for real-time dark store routing. Shipped 6 features in first 6 months."),
    ("Mohit Gupta", "Data Engineer", "Flipkart", ["Python", "Hive", "Spark", "Airflow", "Presto"], 5,
     "Bengaluru", "Managed Flipkart's data lake processing 50TB+ daily. Built self-serve analytics platform used by 500+ stakeholders. Reduced Big Day (sale event) reporting SLA from 24h to 2h."),
    ("Shreya Nair", "Full Stack Engineer", "CRED", ["React", "Python", "Django", "PostgreSQL", "Redis"], 3,
     "Bengaluru", "Built CRED's referral engine driving 20% of new user acquisition. Implemented A/B testing system for growth experiments. Shipped rewards catalog redesign increasing redemption rate by 35%."),
    ("Abhijit Das", "Backend Engineer", "Meesho", ["Java", "Kafka", "Cassandra", "AWS", "Spring Boot"], 4,
     "Bengaluru", "Designed Meesho's reseller notification system delivering 50M+ push notifications daily. Built low-latency read path for supplier catalog using Cassandra. Reduced notification delivery latency from 5s to 200ms."),
    ("Lakshmi Subramanian", "QA Engineer", "Swiggy", ["Python", "Selenium", "Cypress", "k6", "Postman"], 4,
     "Bengaluru", "Built Swiggy's automated testing framework covering 3000+ test cases. Implemented performance testing pipeline catching 95% of regressions pre-production. Reduced release cycle from biweekly to daily."),
    ("Rajesh Pillai", "Backend Engineer", "Paytm", ["Python", "Go", "Kafka", "Redis", "MySQL"], 5,
     "Noida", "Architected Paytm's real-time fraud detection system processing 2M transactions/day with <50ms latency. Reduced false positive rate from 3% to 0.8% using ML-based scoring. System protected ₹10,000Cr+ annually."),
    ("Simran Kaur", "Frontend Engineer", "PhonePe", ["React", "Redux", "CSS-in-JS", "Testing Library", "Webpack"], 3,
     "Bengaluru", "Built PhonePe's web checkout used by 5M+ users monthly. Implemented PWA features increasing conversion from web by 18%. Led accessibility audit bringing WCAG AA compliance."),
    ("Vivek Sharma", "SRE", "Zepto", ["Python", "Go", "Kubernetes", "Terraform", "PagerDuty"], 4,
     "Mumbai", "Built observability stack for Zepto's 40-service architecture. Implemented synthetic monitoring reducing customer-impacting incidents by 60%. Led incident retrospectives improving MTTR by 40%."),
    ("Nidhi Agarwal", "Product Manager", "Razorpay", ["Product Strategy", "SQL", "Figma", "Jira", "Python"], 5,
     "Bengaluru", "Led Razorpay's international expansion to Malaysia and UAE. Grew Razorpay X (banking) from 0 to ₹2000Cr AUM. Managed team of 12 engineers and 2 designers."),
    ("Siddharth Rao", "Backend Engineer", "Flipkart", ["Python", "Go", "Kafka", "PostgreSQL", "gRPC"], 3,
     "Bengaluru", "Built Flipkart's seller performance scoring system aggregating data from 10+ sources. Implemented streaming pipeline for real-time metrics. Reduced data processing time by 80% through parallelization."),
    ("Megha Verma", "Data Scientist", "CRED", ["Python", "XGBoost", "SQL", "Airflow", "Tableau"], 4,
     "Bengaluru", "Built CRED's spend analytics models identifying upgrade opportunities worth ₹500Cr. Designed credit limit recommendation system increasing utilization by 25%. Filed 2 patents for ML-based credit scoring methods."),
    ("Harish Narayanan", "Backend Engineer", "Ola", ["Java", "Spring Boot", "MySQL", "Redis", "Docker"], 5,
     "Bengaluru", "Architected Ola's surge pricing engine processing real-time supply-demand signals. Built driver allocation algorithm reducing pickup ETAs by 15%. System handles 1M+ ride requests daily."),
    ("Divya Menon", "Frontend Engineer", "Meesho", ["React Native", "TypeScript", "Redux", "Firebase", "Jest"], 3,
     "Bengaluru", "Built Meesho's reseller mobile app used by 15M+ users. Implemented offline-first catalog browsing for low-bandwidth markets. Reduced app size by 30% enabling adoption in Tier 2/3 cities."),
    ("Yash Agarwal", "DevOps Engineer", "Swiggy", ["AWS", "Kubernetes", "Helm", "Terraform", "Python"], 4,
     "Bengaluru", "Built Swiggy's multi-cloud disaster recovery setup with RTO of 15 minutes. Implemented cost optimization saving ₹2Cr monthly on AWS. Led migration of 50+ services to Kubernetes."),
    ("Priya Kulkarni", "Backend Engineer", "PhonePe", ["Python", "FastAPI", "PostgreSQL", "Kafka", "Redis"], 3,
     "Bengaluru", "Built PhonePe's UPI transaction reconciliation system handling ₹1000Cr daily. Implemented retry logic achieving 99.8% success rate. Reduced reconciliation discrepancies by 95%."),
    ("Aryan Khanna", "Full Stack Engineer", "CRED", ["Next.js", "Node.js", "TypeScript", "PostgreSQL", "AWS"], 2,
     "Bengaluru", "Built CRED's in-app browser and content platform serving 5M+ monthly readers. Implemented SSR for SEO optimization. Shipped 8 product features in the first year."),
    ("Shruthi Bhat", "ML Engineer", "Flipkart", ["Python", "TensorFlow", "Spark", "Hive", "Scala"], 5,
     "Bengaluru", "Led Flipkart's visual search feature processing 10M+ daily image queries. Built video recommendation system increasing watch time by 40%. Published 3 papers at ECIR and SIGIR."),
    ("Nitin Mishra", "Backend Engineer", "Razorpay", ["Go", "gRPC", "Redis", "MySQL", "Docker"], 3,
     "Bengaluru", "Built Razorpay's subscription billing engine handling 500K+ recurring payments monthly. Implemented idempotent retry mechanism achieving 99.99% payment success rate. Open-sourced Go billing library with 1.2K GitHub stars."),
    ("Aishwarya Pillai", "UX Researcher", "Swiggy", ["User Research", "Figma", "Qualtrics", "SQL", "Dovetail"], 4,
     "Bengaluru", "Conducted 200+ user interviews shaping Swiggy's Instamart product strategy. Ran usability studies reducing new user onboarding drop-off by 30%. Built research ops infrastructure for 10-person UX team."),
    ("Gaurav Tyagi", "Backend Engineer", "Zepto", ["Python", "Django", "PostgreSQL", "Celery", "Redis"], 4,
     "Mumbai", "Built Zepto's driver gamification system increasing delivery efficiency by 20%. Designed real-time earnings dashboard for 10K+ delivery partners. Led backend for Zepto Cafe vertical from 0 to 100K daily orders."),
    ("Meera Shankar", "Cloud Engineer", "Infosys", ["AWS", "Terraform", "Python", "Docker", "Jenkins"], 6,
     "Chennai", "Led cloud security posture management for 3 enterprise banking clients. Designed multi-account AWS landing zone with automated compliance checks. Reduced cloud security incidents by 70% through proactive guardrails."),
    ("Rahul Venkatesh", "Backend Engineer", "Meesho", ["Node.js", "MongoDB", "Kafka", "Redis", "Docker"], 3,
     "Bengaluru", "Built Meesho's live commerce platform enabling real-time product demos by resellers. Implemented WebSocket-based chat and bidding with 10K concurrent users. Feature drove 15% incremental GMV."),
    ("Tanvi Goswami", "Data Engineer", "CRED", ["Python", "dbt", "BigQuery", "Airflow", "SQL"], 3,
     "Bengaluru", "Built CRED's customer 360 data platform unifying signals from 8 touchpoints. Implemented real-time streaming pipeline for behavioral analytics. Reduced analyst data access time from 3 days to self-serve."),
    ("Ajay Krishnamurthy", "Backend Engineer", "PhonePe", ["Java", "Spring Boot", "Cassandra", "Kafka", "AWS"], 6,
     "Bengaluru", "Designed PhonePe's account aggregation service (AA) integrating with 50+ banks. Led team of 5 engineers building open banking APIs. System serves 3M+ monthly active users."),
    ("Naina Chopra", "Frontend Engineer", "Ola", ["Angular", "TypeScript", "NgRx", "RxJS", "Jasmine"], 4,
     "Bengaluru", "Built Ola's operator portal managing 10K+ vehicles. Implemented real-time fleet tracking with WebSocket. Reduced operator support tickets by 40% through self-serve tooling."),
    ("Ravi Shankar", "Platform Engineer", "Razorpay", ["Go", "Kubernetes", "Istio", "ArgoCD", "Helm"], 5,
     "Bengaluru", "Built Razorpay's developer platform enabling 200+ engineers to self-serve deployments. Implemented progressive delivery with automated canary analysis. Reduced deployment failures by 80%."),
    ("Kritika Bose", "Backend Engineer", "Swiggy", ["Python", "FastAPI", "PostgreSQL", "Redis", "Kafka"], 2,
     "Bengaluru", "Built Swiggy's dynamic ETA prediction service using ML-based approach. Improved ETA accuracy from 72% to 89%. Feature increased customer NPS score by 8 points."),
    ("Saurabh Tiwari", "SRE", "Flipkart", ["Python", "Go", "Kubernetes", "Prometheus", "Thanos"], 5,
     "Bengaluru", "Managed observability for Flipkart's Big Billion Days event (500M+ page views). Built multi-cluster Prometheus federation. Reduced alert noise by 70% through ML-based alert correlation."),
    ("Ishaan Malhotra", "Mobile Engineer", "CRED", ["Flutter", "Dart", "Firebase", "REST", "SQLite"], 3,
     "Bengaluru", "Built CRED's cross-platform mobile app from scratch using Flutter (iOS+Android). Implemented biometric authentication and secure enclave storage. App achieved 4.8/5 rating with 10M+ downloads."),
    ("Sanika Joshi", "Backend Engineer", "Zepto", ["Go", "PostgreSQL", "Redis", "Docker", "gRPC"], 2,
     "Mumbai", "Built Zepto's inventory management microservice handling real-time stock updates. Implemented optimistic locking for concurrent order processing. Reduced overselling incidents by 99%."),
    ("Tarun Nair", "Data Scientist", "Meesho", ["Python", "LightGBM", "Spark", "SQL", "MLflow"], 4,
     "Bengaluru", "Built Meesho's supplier risk scoring model reducing catalog quality issues by 35%. Designed pricing recommendation system increasing supplier GMV by 18%. Manages ML lifecycle for 15+ production models."),
]


async def run_if_empty(db: AsyncSession):
    existing = await db.execute(select(Candidate).limit(1))
    if existing.scalar_one_or_none():
        return

    demo_user = User(
        email="demo@techcorp.io",
        hashed_password=hash_password("demo1234"),
        full_name="Priya Mehta",
        company="TechCorp India",
        role="recruiter",
    )
    db.add(demo_user)
    await db.flush()

    now = datetime.now(timezone.utc)
    candidates = []
    for i, (name, role, company, skills, exp, location, bio) in enumerate(CANDIDATE_DATA):
        assessment = random.uniform(60, 95)
        activity = random.uniform(40, 90)
        last_active = now - timedelta(days=random.randint(0, 30))
        candidate = Candidate(
            owner_id=demo_user.id,
            full_name=name,
            email=f"{name.lower().replace(' ', '.')}@example.com",
            current_role=role,
            current_company=company,
            skills=skills,
            years_experience=float(exp),
            location=location,
            bio=bio,
            assessment_score=round(assessment, 1),
            activity_score=round(activity, 1),
            last_active=last_active,
            status="active",
            source="aria_indexed",
        )
        db.add(candidate)
        candidates.append(candidate)

    await db.flush()

    job_role_1 = JobRole(
        recruiter_id=demo_user.id,
        title="Senior Backend Engineer",
        department="Engineering",
        location="Bengaluru (Hybrid)",
        description="We are looking for a Senior Backend Engineer to join our core platform team. You will design and build high-throughput distributed systems, mentor junior engineers, and drive architectural decisions. We move fast, ship often, and care deeply about reliability.",
        required_skills=["Python", "Go", "PostgreSQL", "Kafka", "Kubernetes"],
        nice_to_have_skills=["Rust", "ClickHouse", "Istio"],
        min_experience=3,
        max_experience=7,
        salary_min=3000000,
        salary_max=5000000,
        employment_type="full-time",
        status="active",
    )
    job_role_2 = JobRole(
        recruiter_id=demo_user.id,
        title="ML Engineer",
        department="AI/ML",
        location="Bengaluru (Remote-friendly)",
        description="Join our AI team to build next-generation ML systems powering personalization, fraud detection, and demand forecasting. You will work across the full ML lifecycle from feature engineering to production deployment and monitoring.",
        required_skills=["Python", "TensorFlow", "PyTorch", "Spark", "MLflow"],
        nice_to_have_skills=["Triton", "ONNX", "Kubeflow"],
        min_experience=2,
        max_experience=6,
        salary_min=2500000,
        salary_max=4500000,
        employment_type="full-time",
        status="active",
    )
    db.add(job_role_1)
    db.add(job_role_2)
    await db.flush()

    prediction_1 = Prediction(
        recruiter_id=demo_user.id,
        role_title="Senior DevOps Engineer",
        department="Infrastructure",
        predicted_month="August 2026",
        confidence=87,
        signals=[
            "3 backend roles posted in last 60 days",
            "AWS skill demand frequency high",
            "Infrastructure gap detected in team composition",
        ],
        reasoning="Rapid backend scaling signals infrastructure capacity requirements. Based on historical patterns, DevOps hiring follows backend team growth by 2-3 months.",
        status="active",
    )
    prediction_2 = Prediction(
        recruiter_id=demo_user.id,
        role_title="Senior Product Designer",
        department="Design",
        predicted_month="September 2026",
        confidence=73,
        signals=[
            "Frontend hiring accelerating (+4 roles in Q1)",
            "Design system mentioned in 3 recent JDs",
            "User research gap in current team",
        ],
        reasoning="Frontend engineering pace suggests UX debt accumulation. A senior designer is typically needed when frontend team exceeds 5 engineers.",
        status="active",
    )
    prediction_3 = Prediction(
        recruiter_id=demo_user.id,
        role_title="Data Engineer",
        department="Data Platform",
        predicted_month="December 2026",
        confidence=61,
        signals=[
            "Analytics tooling skill requests increasing",
            "ML roles on Q3 hiring plan",
            "Data pipeline complexity growing",
        ],
        reasoning="ML team expansion will require dedicated data engineering support. Current reliance on backend engineers for data pipelines is a scaling bottleneck.",
        status="active",
    )
    db.add_all([prediction_1, prediction_2, prediction_3])

    campaign_1 = OutreachCampaign(
        job_role_id=job_role_1.id,
        name="Backend Engineers Q3 2026",
        description="Targeted outreach for senior backend engineers at top Indian startups",
        status="active",
        sent_count=3,
        opened_count=2,
        replied_count=1,
    )
    campaign_2 = OutreachCampaign(
        job_role_id=job_role_2.id,
        name="ML Engineers — AI Push",
        description="Outreach for ML engineers with production model experience",
        status="active",
        sent_count=3,
        opened_count=1,
        replied_count=0,
    )
    db.add(campaign_1)
    db.add(campaign_2)
    await db.flush()

    backend_candidates = [c for c in candidates if any(s in (c.skills or []) for s in ["Python", "Go", "Java"])][:3]
    ml_candidates = [c for c in candidates if any(s in (c.skills or []) for s in ["TensorFlow", "PyTorch", "Python", "Spark"])][:3]

    for i, cand in enumerate(backend_candidates):
        msg = OutreachMessage(
            campaign_id=campaign_1.id,
            candidate_id=cand.id,
            subject=f"Exciting Senior Backend Engineer opportunity — {cand.full_name.split()[0]}, we think you'd be a great fit",
            body=f"""Hi {cand.full_name.split()[0]},

I came across your profile and was genuinely impressed by your backend work at {cand.current_company}. Your experience with {', '.join((cand.skills or [])[:3])} is exactly what our platform team is looking for.

We're building a high-scale platform at TechCorp India and are looking for a Senior Backend Engineer who can help us architect the next generation of our systems. Given your {cand.years_experience} years of experience, I think you could make a real impact here.

We're a team that ships fast, cares deeply about reliability, and gives engineers real ownership. I'd love to have a quick 20-minute chat to share what we're building.

Would you be open to connecting this week?

Best,
Priya Mehta
Head of Engineering, TechCorp India""",
            status=["sent", "opened", "replied"][i % 3],
            sent_at=now - timedelta(days=3-i),
            opened_at=now - timedelta(days=2) if i <= 1 else None,
            replied_at=now - timedelta(days=1) if i == 0 else None,
        )
        db.add(msg)

    for i, cand in enumerate(ml_candidates):
        msg = OutreachMessage(
            campaign_id=campaign_2.id,
            candidate_id=cand.id,
            subject=f"ML Engineer role at TechCorp — your {(cand.skills or ['ML'])[0]} background caught our attention",
            body=f"""Hi {cand.full_name.split()[0]},

Your ML background at {cand.current_company} stood out to us, particularly your work with {', '.join((cand.skills or [])[:3])}.

We're growing our AI/ML team at TechCorp India and are looking for engineers who can take models from research to production. With your {cand.years_experience} years of hands-on experience, you'd be a great addition to our team.

Our ML platform currently runs 50+ production models and we're looking for someone to help scale that to 200+. It's a greenfield opportunity with real impact.

Would you be interested in a quick call this week?

Best,
Priya Mehta
Head of Engineering, TechCorp India""",
            status=["sent", "sent", "opened"][i % 3],
            sent_at=now - timedelta(days=2-i) if i < 2 else None,
            opened_at=now - timedelta(hours=5) if i == 2 else None,
        )
        db.add(msg)

    await db.flush()

    eval_candidates = candidates[:5]
    for i, cand in enumerate(eval_candidates):
        overall = round(random.uniform(72, 94), 1)
        technical = round(random.uniform(70, 95), 1)
        experience = round(random.uniform(65, 90), 1)
        culture = round(random.uniform(70, 90), 1)
        similarity = round(random.uniform(0.6, 0.92), 3)

        evaluation = Evaluation(
            candidate_id=cand.id,
            job_role_id=job_role_1.id,
            overall_score=overall,
            technical_score=technical,
            experience_score=experience,
            culture_score=culture,
            assessment_score=cand.assessment_score,
            availability_score=cand.activity_score,
            similarity_score=similarity,
            dimension_breakdown={
                "technical": technical,
                "experience": experience,
                "culture": culture,
                "assessment": cand.assessment_score,
                "availability": cand.activity_score,
                "similarity": similarity * 100,
            },
            llm_summary=f"{cand.full_name} is a strong {cand.current_role} from {cand.current_company} with {cand.years_experience} years of experience. Their background in {', '.join((cand.skills or [])[:3])} aligns well with the Senior Backend Engineer role.",
            llm_recommendation="Strongly recommended for technical interview. Candidate shows excellent system design fundamentals and production experience.",
            status="shortlisted" if overall >= 80 else "pending",
            evaluated_by="aria",
        )
        db.add(evaluation)

    await db.flush()

    for agent_name, actions in [
        ("Scout", [
            ("index_and_match", "success", f"Indexed 50 candidates, matched 42 for 'Senior Backend Engineer'"),
            ("index_and_match", "success", f"Indexed 50 candidates, matched 38 for 'ML Engineer'"),
        ]),
        ("Evaluator", [
            ("batch_evaluate", "success", "Evaluated 42 candidates, 12 shortlisted for 'Senior Backend Engineer'"),
            ("batch_evaluate", "success", "Evaluated 38 candidates, 9 shortlisted for 'ML Engineer'"),
        ]),
        ("Engager", [
            ("draft_outreach", "success", "Drafted outreach for Rahul Sharma re: Senior Backend Engineer"),
            ("draft_outreach", "success", "Drafted outreach for Neha Joshi re: ML Engineer"),
            ("send_message", "success", "Message sent to candidate"),
        ]),
        ("Predictor", [
            ("forecast_hiring", "success", "Generated 3 new predictions for TechCorp India"),
        ]),
    ]:
        for action, status, message in actions:
            log = AgentLog(
                agent_name=agent_name,
                action=action,
                status=status,
                message=message,
                duration_ms=random.randint(200, 3000),
            )
            db.add(log)

    await db.flush()
    print("ARIA seeding complete — 50 candidates, 2 job roles loaded")
