"""Catalog of B.Tech career paths and database seeding helper."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import CareerPath

CAREER_CATALOG: list[dict] = [
    # A. Software Engineering
    {
        "id": "software-engineer",
        "title": "Software Engineer",
        "category": "Software Engineering",
        "description": "Design, build, test, and maintain reliable software systems using strong problem-solving, data structures, and engineering fundamentals.",
        "icon": "code-2",
        "required_skills": ["DSA", "OOP", "Git & GitHub", "Databases (SQL)", "System Design Basics"],
        "career_info": {
            "focus": "Core CS fundamentals, algorithms, clean code, and scalable software design",
            "ideal_for": "Students aiming for product-based software engineering roles and internships",
            "primary_languages": ["C++", "Java", "Python"],
        },
    },
    {
        "id": "full-stack-developer",
        "title": "Full Stack Developer",
        "category": "Software Engineering",
        "description": "Build end-to-end web applications covering responsive user interfaces, RESTful backend APIs, databases, and cloud deployment.",
        "icon": "layers",
        "required_skills": ["HTML/CSS/JS", "Backend APIs", "PostgreSQL", "Authentication", "Deployment"],
        "career_info": {
            "focus": "Frontend UI + Backend APIs + Relational Databases + Cloud Hosting",
            "ideal_for": "Students who enjoy building complete web products from scratch",
            "primary_languages": ["JavaScript", "Python", "SQL"],
        },
    },
    {
        "id": "frontend-developer",
        "title": "Frontend Developer",
        "category": "Software Engineering",
        "description": "Craft accessible, responsive, high-performance user interfaces and interactive web experiences for modern browsers.",
        "icon": "layout",
        "required_skills": ["HTML5", "CSS3", "JavaScript (ES6+)", "Responsive Design", "Web Performance"],
        "career_info": {
            "focus": "UI architecture, accessibility, state management, and browser APIs",
            "ideal_for": "Students with an eye for visual design and interactive UX",
            "primary_languages": ["JavaScript", "TypeScript"],
        },
    },
    {
        "id": "backend-developer",
        "title": "Backend Developer",
        "category": "Software Engineering",
        "description": "Architect server-side APIs, data pipelines, authentication, caching, and reliable database schemas powering modern applications.",
        "icon": "server",
        "required_skills": ["Python/Java", "REST APIs", "PostgreSQL", "Security & Auth", "Testing"],
        "career_info": {
            "focus": "Server logic, database modeling, security, and API reliability",
            "ideal_for": "Students who enjoy logic, data modeling, and system architecture",
            "primary_languages": ["Python", "Java", "Go"],
        },
    },
    {
        "id": "mobile-application-developer",
        "title": "Mobile Application Developer",
        "category": "Software Engineering",
        "description": "Develop native and cross-platform Android and iOS mobile apps with smooth UI, offline storage, and API integration.",
        "icon": "smartphone",
        "required_skills": ["Kotlin/Flutter", "Mobile UI", "Local Storage", "REST Integration", "App Lifecycle"],
        "career_info": {
            "focus": "Mobile UX, device capabilities, state management, and store publishing",
            "ideal_for": "Students who want to ship apps directly to users' phones",
            "primary_languages": ["Kotlin", "Dart", "Swift"],
        },
    },
    {
        "id": "java-developer",
        "title": "Java Developer",
        "category": "Software Engineering",
        "description": "Build enterprise-grade backend services, microservices, and scalable systems using Java and its mature ecosystem.",
        "icon": "coffee",
        "required_skills": ["Core Java", "OOP & Collections", "Spring Boot", "SQL/JDBC", "JUnit Testing"],
        "career_info": {
            "focus": "Strong OOP, enterprise backend frameworks, concurrency, and SQL",
            "ideal_for": "Students targeting enterprise tech companies and robust backend roles",
            "primary_languages": ["Java", "SQL"],
        },
    },
    {
        "id": "python-developer",
        "title": "Python Developer",
        "category": "Software Engineering",
        "description": "Write clean, maintainable backend services, automation tools, and data-driven applications with Python and modern web frameworks.",
        "icon": "terminal",
        "required_skills": ["Core Python", "FastAPI/Django", "PostgreSQL", "Pytest", "API Design"],
        "career_info": {
            "focus": "Pythonic architecture, APIs, automation, and database integration",
            "ideal_for": "Beginners and builders seeking fast productivity across web and AI",
            "primary_languages": ["Python", "SQL"],
        },
    },
    {
        "id": "cpp-developer",
        "title": "C++ Developer",
        "category": "Software Engineering",
        "description": "Master memory management, STL, competitive programming, and performance-critical systems software using modern C++.",
        "icon": "cpu",
        "required_skills": ["Modern C++", "STL", "DSA", "Memory Management", "OS & Networking"],
        "career_info": {
            "focus": "Low-level performance, algorithms, pointers, and systems engineering",
            "ideal_for": "Students interested in systems, game engines, HFT, and competitive coding",
            "primary_languages": ["C++", "C"],
        },
    },

    # B. Data and Analytics
    {
        "id": "data-analyst",
        "title": "Data Analyst",
        "category": "Data and Analytics",
        "description": "Clean, explore, and visualize business datasets to uncover actionable insights using SQL, spreadsheets, Python, and BI tools.",
        "icon": "bar-chart-3",
        "required_skills": ["SQL", "Excel", "Python (Pandas)", "Power BI/Tableau", "Statistics"],
        "career_info": {
            "focus": "Querying databases, cleaning messy data, dashboards, and storytelling",
            "ideal_for": "Students who like numbers, business questions, and visual reporting",
            "primary_languages": ["SQL", "Python"],
        },
    },
    {
        "id": "data-scientist",
        "title": "Data Scientist",
        "category": "Data and Analytics",
        "description": "Combine statistics, Python programming, and machine learning models to solve predictive and analytical problems.",
        "icon": "flask-conical",
        "required_skills": ["Python", "Statistics & Probability", "SQL", "Pandas/Scikit-learn", "Data Storytelling"],
        "career_info": {
            "focus": "Statistical modeling, hypothesis testing, feature engineering, and ML",
            "ideal_for": "Students with curiosity in math, experimentation, and predictive modeling",
            "primary_languages": ["Python", "SQL"],
        },
    },
    {
        "id": "data-engineer",
        "title": "Data Engineer",
        "category": "Data and Analytics",
        "description": "Design reliable ETL/ELT pipelines, data warehouses, and distributed processing workflows that power analytics and ML.",
        "icon": "database",
        "required_skills": ["Advanced SQL", "Python", "ETL Pipelines", "Data Modeling", "Cloud Warehouses"],
        "career_info": {
            "focus": "Data infrastructure, schema design, batch/streaming pipelines, and quality",
            "ideal_for": "Students who prefer software engineering applied to large-scale data",
            "primary_languages": ["SQL", "Python"],
        },
    },
    {
        "id": "business-intelligence-analyst",
        "title": "Business Intelligence Analyst",
        "category": "Data and Analytics",
        "description": "Translate organizational metrics into executive dashboards, KPI frameworks, and self-serve reporting systems.",
        "icon": "pie-chart",
        "required_skills": ["SQL", "Power BI/Tableau", "Data Modeling", "Excel", "KPI Design"],
        "career_info": {
            "focus": "Star schemas, DAX/BI calculations, business metrics, and communication",
            "ideal_for": "Students bridging engineering data with product and business decisions",
            "primary_languages": ["SQL", "DAX"],
        },
    },
    {
        "id": "machine-learning-engineer",
        "title": "Machine Learning Engineer",
        "category": "Data and Analytics",
        "description": "Take machine learning models from experimentation into reliable, monitored production APIs and scalable pipelines.",
        "icon": "brain-circuit",
        "required_skills": ["Python", "Scikit-learn/PyTorch", "Linear Algebra", "FastAPI", "MLOps Basics"],
        "career_info": {
            "focus": "Production ML systems, model evaluation, serving APIs, and math foundations",
            "ideal_for": "Students who want both strong software engineering and ML depth",
            "primary_languages": ["Python", "SQL"],
        },
    },
    {
        "id": "ai-engineer",
        "title": "AI Engineer",
        "category": "Data and Analytics",
        "description": "Build intelligent applications powered by foundation models, retrieval pipelines, structured outputs, and evaluation harnesses.",
        "icon": "sparkles",
        "required_skills": ["Python", "LLM APIs", "Prompt & Context Design", "FastAPI", "Evaluation & Safety"],
        "career_info": {
            "focus": "Applied generative AI, RAG systems, API orchestration, and reliability",
            "ideal_for": "Students excited to build real-world AI-native software products",
            "primary_languages": ["Python", "JavaScript"],
        },
    },

    # C. Competitive Examinations
    {
        "id": "gate-cse",
        "title": "GATE CSE",
        "category": "Competitive Examinations",
        "description": "Structured preparation for GATE Computer Science & IT covering Engineering Mathematics, Algorithms, OS, DBMS, CN, and COA.",
        "icon": "graduation-cap",
        "required_skills": ["Discrete Math", "Data Structures & Algorithms", "Operating Systems", "DBMS", "Computer Networks"],
        "career_info": {
            "focus": "Conceptual depth in core CS subjects, PYQs, and timed mock test analysis",
            "ideal_for": "CSE/IT/AI students targeting M.Tech at IITs/IISc or PSU roles",
            "primary_languages": ["C (for GATE tracing)"],
        },
    },
    {
        "id": "gate-ece",
        "title": "GATE ECE",
        "category": "Competitive Examinations",
        "description": "Targeted GATE Electronics & Communication prep spanning Networks, Signals & Systems, Analog/Digital Circuits, and Communications.",
        "icon": "radio",
        "required_skills": ["Engineering Math", "Network Theory", "Signals & Systems", "Analog & Digital", "Control Systems"],
        "career_info": {
            "focus": "Mathematical problem-solving in core electronics and communication systems",
            "ideal_for": "ECE students aiming for IIT M.Tech, VLSI specialization, or PSUs",
            "primary_languages": ["C / MATLAB (supporting)"],
        },
    },
    {
        "id": "gate-eee",
        "title": "GATE EEE",
        "category": "Competitive Examinations",
        "description": "Comprehensive GATE Electrical Engineering plan across Electric Circuits, Machines, Power Systems, Power Electronics, and Control.",
        "icon": "zap",
        "required_skills": ["Engineering Math", "Electric Circuits", "Electrical Machines", "Power Systems", "Power Electronics"],
        "career_info": {
            "focus": "Core electrical engineering analysis, numerical accuracy, and PYQ mastery",
            "ideal_for": "EEE students targeting PSUs or top postgraduate power/control programs",
            "primary_languages": ["MATLAB / C (supporting)"],
        },
    },
    {
        "id": "gate-mechanical-engineering",
        "title": "GATE Mechanical Engineering",
        "category": "Competitive Examinations",
        "description": "Disciplined GATE ME preparation covering Thermodynamics, Fluid Mechanics, Strength of Materials, Theory of Machines, and Manufacturing.",
        "icon": "cog",
        "required_skills": ["Engineering Math", "Thermodynamics", "Fluid Mechanics", "SOM", "Manufacturing"],
        "career_info": {
            "focus": "Core mechanical concepts, numerical problem solving, and formula revision",
            "ideal_for": "Mechanical students aiming for PSU engineering roles or IIT M.Tech",
            "primary_languages": ["None primary (Core ME)"],
        },
    },
    {
        "id": "gate-civil-engineering",
        "title": "GATE Civil Engineering",
        "category": "Competitive Examinations",
        "description": "Focused GATE CE study roadmap covering Structural Analysis, Geotechnical, Environmental, Water Resources, and Transportation Engineering.",
        "icon": "building-2",
        "required_skills": ["Engineering Math", "Structural Analysis", "Geotechnical Engg", "Fluid Mechanics", "Environmental Engg"],
        "career_info": {
            "focus": "Core civil design fundamentals, IS code concepts, and mock test strategy",
            "ideal_for": "Civil Engineering students targeting PSUs, IES foundation, or M.Tech",
            "primary_languages": ["None primary (Core CE)"],
        },
    },

    # D. Emerging Technologies
    {
        "id": "artificial-intelligence",
        "title": "Artificial Intelligence",
        "category": "Emerging Technologies",
        "description": "Explore search, reasoning, machine learning, neural networks, and modern generative AI systems with strong math and Python foundations.",
        "icon": "bot",
        "required_skills": ["Python", "Linear Algebra & Calc", "Probability", "Deep Learning", "Applied AI Systems"],
        "career_info": {
            "focus": "Foundational AI algorithms through modern deep learning and LLM systems",
            "ideal_for": "Students eager to specialize in intelligent systems and AI research/engineering",
            "primary_languages": ["Python"],
        },
    },
    {
        "id": "machine-learning",
        "title": "Machine Learning",
        "category": "Emerging Technologies",
        "description": "Learn supervised and unsupervised algorithms, neural networks, model evaluation, and applied experimentation from first principles.",
        "icon": "network",
        "required_skills": ["Python", "NumPy & Pandas", "Statistics", "Scikit-learn", "Deep Learning"],
        "career_info": {
            "focus": "Pattern recognition, mathematical intuition, and hands-on model building",
            "ideal_for": "Students wanting deep competence in predictive modeling and ML",
            "primary_languages": ["Python"],
        },
    },
    {
        "id": "cybersecurity",
        "title": "Cybersecurity",
        "category": "Emerging Technologies",
        "description": "Build defensive and offensive security skills across Linux, computer networks, web application security, and vulnerability analysis.",
        "icon": "shield-check",
        "required_skills": ["Linux & Bash", "Computer Networks", "Web Security (OWASP)", "Python Scripting", "Cryptography Basics"],
        "career_info": {
            "focus": "Networking internals, secure coding, ethical testing, and defensive hygiene",
            "ideal_for": "Students passionate about protecting systems, networks, and applications",
            "primary_languages": ["Python", "Bash"],
        },
    },
    {
        "id": "cloud-computing",
        "title": "Cloud Computing",
        "category": "Emerging Technologies",
        "description": "Understand cloud architecture, compute, storage, IAM, networking, serverless patterns, and infrastructure automation.",
        "icon": "cloud",
        "required_skills": ["Linux", "Networking Basics", "Cloud Services (AWS/GCP)", "IAM & Security", "Containers"],
        "career_info": {
            "focus": "Scalable cloud infrastructure, serverless deployment, and reliability",
            "ideal_for": "Students interested in backend infrastructure and distributed cloud platforms",
            "primary_languages": ["Python", "Bash"],
        },
    },
    {
        "id": "devops-engineering",
        "title": "DevOps Engineering",
        "category": "Emerging Technologies",
        "description": "Bridge development and operations using Linux, Git workflows, CI/CD pipelines, Docker, Kubernetes, and observability.",
        "icon": "git-branch",
        "required_skills": ["Linux & Shell", "Git & CI/CD", "Docker", "Infrastructure as Code", "Monitoring"],
        "career_info": {
            "focus": "Automation, continuous delivery, containerization, and system reliability",
            "ideal_for": "Students who enjoy automation, tooling, and keeping production systems healthy",
            "primary_languages": ["Python", "Bash", "YAML"],
        },
    },
    {
        "id": "blockchain-development",
        "title": "Blockchain Development",
        "category": "Emerging Technologies",
        "description": "Learn distributed ledgers, cryptography fundamentals, smart contracts, security auditing basics, and decentralized app integration.",
        "icon": "blocks",
        "required_skills": ["JavaScript", "Solidity", "Cryptography Basics", "Smart Contract Testing", "Web3 Integration"],
        "career_info": {
            "focus": "Smart contract security, EVM fundamentals, and decentralized protocols",
            "ideal_for": "Students interested in cryptographic protocols and smart contract systems",
            "primary_languages": ["Solidity", "JavaScript"],
        },
    },

    # E. Government and Higher Education
    {
        "id": "government-technical-examinations",
        "title": "Government Technical Examinations",
        "category": "Government and Higher Education",
        "description": "Prepare systematically for technical public-sector exams (ISRO, BARC, NIC, SSC JE, ESE basics) alongside B.Tech coursework.",
        "icon": "landmark",
        "required_skills": ["Core Branch Subjects", "Quantitative Aptitude", "Reasoning", "Technical MCQs", "PYQ Practice"],
        "career_info": {
            "focus": "Core engineering syllabus alignment, aptitude speed, and exam strategy",
            "ideal_for": "Students aiming for scientific/engineering roles in government organizations",
            "primary_languages": ["Branch-specific"],
        },
    },
    {
        "id": "mtech-preparation",
        "title": "M.Tech Preparation",
        "category": "Government and Higher Education",
        "description": "Plan your undergraduate academics, GATE preparation, research mini-projects, and specialization choices for top M.Tech admissions.",
        "icon": "book-open-check",
        "required_skills": ["Core Branch Mastery", "Engineering Mathematics", "GATE PYQs", "Technical Writing", "Academic Projects"],
        "career_info": {
            "focus": "Strong CGPA, competitive exam rank, and specialization readiness",
            "ideal_for": "Students planning postgraduate engineering degrees at premier institutes",
            "primary_languages": ["Branch-specific"],
        },
    },
    {
        "id": "research-and-higher-studies",
        "title": "Research and Higher Studies",
        "category": "Government and Higher Education",
        "description": "Build a strong research profile through literature reviews, faculty-mentored projects, publications, CGPA, and MS/PhD readiness.",
        "icon": "microscope",
        "required_skills": ["Strong CGPA", "Research Methodology", "Python/Simulation Tools", "Technical Reading", "Academic Projects"],
        "career_info": {
            "focus": "Deep domain curiosity, research internships, and graduate school preparation",
            "ideal_for": "Students considering MS/PhD programs or R&D labs in India or abroad",
            "primary_languages": ["Python", "LaTeX"],
        },
    },
]


def seed_career_paths(db: Session) -> int:
    """Ensure all predefined career paths exist and stay up to date."""
    inserted = 0
    existing = {c.id: c for c in db.query(CareerPath).all()}
    for item in CAREER_CATALOG:
        record = existing.get(item["id"])
        if record is None:
            db.add(
                CareerPath(
                    id=item["id"],
                    title=item["title"],
                    category=item["category"],
                    description=item["description"],
                    icon=item["icon"],
                    required_skills=item["required_skills"],
                    career_info=item["career_info"],
                    is_active=True,
                )
            )
            inserted += 1
        else:
            record.title = item["title"]
            record.category = item["category"]
            record.description = item["description"]
            record.icon = item["icon"]
            record.required_skills = item["required_skills"]
            record.career_info = item["career_info"]
            record.is_active = True
    db.commit()
    return inserted
