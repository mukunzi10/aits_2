# Software Requirements Specification (SRS) for AITS

## RP MUSANZE COLLEGE
DEPARTMENT OF INFORMATION AND COMMUNICATION TECHNOLOGY
BACHELOR OF TECHNOLOGY IN INFORMATION TECHNOLOGY 
AI-Driven Personalized Travel
Recommendation System for Rwanda
with AI-Powered Chatbot Interface
Submitted By	Munyakayanza Yvonne
Registration No.	25RP19168
Supervisor	Mr. UWINEZA Joseph
Version	 Capstone Project
Date	April 2026 — Musanze, Rwanda
 
1. Introduction
1.1 Purpose
This Software Requirements Specification Document (SRSD) formally defines all functional, non-functional, and interface requirements for the AI-Driven Personalized Travel Recommendation System for Rwanda, including its integrated AI-Powered Chatbot Interface. The document serves as the authoritative reference for system design, development, testing, and validation, ensuring a precise shared understanding among all stakeholders, developers, quality assurance engineers, and end users.
1.2 Scope
The system referred to hereinafter as the AI Travel System (AITS) is a full-stack web-based intelligent application designed to provide personalized tourism recommendations to tourists visiting Rwanda. The AITS encompasses the following functional domains:
•	Natural language preference collection via an AI-powered chatbot interface
•	AI/ML-based recommendation engine using hybrid collaborative and content-based filtering
•	Tourism dataset and database management for Rwanda's key attractions
•	Role-Based Access Control (RBAC) for tourists, local travelers, and administrators
•	Personalized recommendation generation with suitability scores (%)
•	User session and feedback management
Out of Scope: Real-time booking, payment processing, financial transactions, non-tourism services, and offline functionality are excluded from the current version.
1.3 Intended Audience
Audience	Relevance
Project Supervisor	Academic oversight, approval, and guidance
System Developers	Implementation reference for all software components
QA / Test Engineers	Basis for test case design and acceptance criteria
Tourists & Local Travelers	Understanding of system capabilities and interaction flows
System Administrators	Data management, system performance oversight
University Evaluators	Academic assessment of project scope and rigor




2. Overall System Description
2.1 Product Perspective
The AI Travel System is a standalone, purpose-built web application that integrates a machine learning recommendation engine, a conversational chatbot interface, and a user management database into a cohesive platform. It operates as a three-tier architecture (Presentation → Application → Data) and is specifically tailored to Rwanda's geographic, cultural, and tourism infrastructure context.
A critical architectural decision governs this system: the AI recommendation engine operates exclusively against a pre-trained tourism dataset ,it does NOT query the live MySQL database to generate recommendations. The MySQL database is dedicated solely to user management (authentication, roles, sessions, and audit records). This separation ensures recommendation performance is independent of database load and that the trained ML model is  the single source of truth for all tourism knowledge.
2.2 System Context and Architecture Overview
The AITS comprises three interacting layers with a clearly separated data architecture:
•	Presentation Layer (User Interface): Chatbot interface for natural language preference input, recommendation display, and user interaction built with HTML5, CSS3, and JavaScript.
•	Application Layer (AI Processing Engine): Python and NodeJS backend processing user inputs through machine learning models. All recommendation inference runs against the in-memory tourism dataset and pre-trained model artifacts no live database calls are involved in recommendation generation.
•	Data Layer: Split Architecture: (1) Tourism Dataset (CSV/JSON flat file): A structured, versioned dataset of Rwandan tourist attractions used exclusively for AI model training and real-time recommendation inference. (2) User Management Database (MySQL 8.0): Stores only user accounts, roles, session tokens, and access control records. The database has zero involvement in recommendation generation.
2.3 Product Functions Summary
#	Module	Primary Function
1	User Management	Lightweight access control, admin authentication, tourist session management
2	Preference Collection (Chatbot)	NLP-powered conversational interface to capture tourist preferences
3	AI Recommendation Engine	ML-based analysis and hybrid recommendation generation with suitability scores
4	Tourism Dataset Management	Admin-managed versioned dataset (CSV/JSON) of Rwanda tourist attractions used for AI model training and inference
5	Recommendation Display	Ranked, scored destination cards with descriptions and comparative suitability
6	Session Management	Session history 

2.4 User Classes and Characteristics
User Type	Description	Responsibilities & Capabilities
Tourist	Local and international visitors	Input travel preferences, receive and explore personalized recommendations, provide feedback
Local Traveler	Rwanda residents exploring destinations	Use system for domestic trip planning and personalized destination discovery  
System Administrator	Designated system manager	Manage tourism data and database, update dataset, monitor system performance, manage user access

2.5 Operating Environment
Client Devices: Desktop/Laptop (minimum 4 GB RAM, dual-core processor), Mobile Devices (Android 10+ or iOS 13+, minimum 2 GB RAM). Server: Quad-core 2.5 GHz CPU or higher, minimum 8 GB RAM, 500 GB SSD storage. Software: Ubuntu 22.04 LTS (server OS), MySQL 8.0 (user management database only), Python / Node.js (backend), HTML5/CSS3/JavaScript (frontend), Scikit-learn, Pandas, NumPy (AI/dataset libraries). Tourism Dataset: Structured CSV/JSON file loaded into memory at runtime for recommendation inference. Browsers: Chrome, Firefox, Edge, Safari. Network: Minimum 5 Mbps bandwidth.
2.6 Constraints
•	The system requires a stable internet connection; no offline functionality is supported.
•	AI model recommendation accuracy is dependent on the quality and completeness of the tourism dataset.
•	System performance and response time may vary based on server capacity and query complexity.
•	Users must possess basic digital literacy to interact with the chatbot interface.
•	Initial deployment supports English language only; Kinyarwanda support is a future enhancement.
•	The system does not support bookings, reservations, or financial transactions.
2.7 Assumptions and Dependencies
•	Rwanda's major tourist attractions maintain stable and accessible online presence for data sourcing.
•	Tourism datasets from RDB and accredited platforms are obtainable for model training.
•	Target users possess at minimum basic smartphone or web browser literacy.
•	The AI recommendation engine relies on Python-based ML libraries (Scikit-learn); availability depends on runtime environment.
•	Hosting environment provides secure cloud or data-center infrastructure with firewall protection and automated backup.
 
3. System Users and Role-Based Access Control
3.1 RBAC Overview
The AITS enforces Role-Based Access Control (RBAC) to ensure data security, operational integrity, and appropriate feature access. Permissions are granted at the role level and cannot be escalated without administrator authorization. Given the lightweight nature of the system (tourists do not require complex registration), RBAC focuses primarily on distinguishing between public-facing tourist interactions and administrator-controlled data management functions.
3.2 Role Definitions and Permissions Matrix
Capability	Tourist / Local Traveler	System Admin	Guest (Unregistered)
Access chatbot interface	✔ Full	✔ Full	✔ Full
Input travel preferences	✔ Full	✔ Full	✔ Full
Receive personalized recommendations	✔ Full	✔ Full	✔ Full
View attraction details	✔ Full	✔ Full	✔ Full
Submit recommendation feedback / rating	✔ Full	✔ Full	✗
View session history	✔ Own sessions	✔ All sessions	✗
Manage tourism dataset and database	✗	✔ Full	✗
Add / edit / delete tourist attractions	✗	✔ Full	✗
Monitor system performance logs	✗	✔ Full	✗
Manage user accounts	✗	✔ Full	✗
Configure AI model parameters	✗	✔ Full	✗
Export tourism data reports	✗	✔ Full	✗

3.3 Role-Based Functional Requirements
FR-U1: The system shall support a minimum of three distinct user roles: Tourist/Local Traveler, System Administrator, and Guest (unauthenticated).
FR-U2: The system shall enforce role-based access restrictions on all protected endpoints and administrative views.
FR-U3: Tourists shall access the chatbot and recommendation features without complex mandatory registration, supporting frictionless engagement.
FR-U4: Only the Admin role shall create, modify, or deactivate attraction records and system configurations.
FR-U5: All administrative actions (data updates, deletions, configuration changes) shall be recorded in an immutable audit log with timestamp and actor identity.
FR-U6: The system shall provide secure session management including JWT-based authentication with configurable token expiry.
 
4. Functional Requirements
Priority Legend: MUST HAVE  |  SHOULD HAVE  |  COULD HAVE
4.1 Module 1: User Management
This module governs tourist/traveler access, administrator authentication, and user session lifecycle.
FR ID	Requirement	Priority
FR1.1	The system shall allow tourists to access the chatbot and recommendation features without mandatory account registration.	MUST HAVE
FR1.2	The system shall provide a secure administrator login interface requiring registered email and password.	MUST HAVE
FR1.3	The system shall enforce Multi-Factor Authentication (MFA) for Administrator accounts.	MUST HAVE
FR1.4	The system shall issue JWT tokens with a configurable expiry (default: 8 hours) for administrator session management.	MUST HAVE
FR1.5	The system shall support secure password reset for administrator accounts via registered email with a time-limited token.	MUST HAVE
FR1.6	The system shall log all administrator login attempts (successful and failed) with IP address, timestamp, and outcome.	SHOULD HAVE
FR1.7	The system shall automatically lock administrator accounts after five consecutive failed login attempts and require manual unlock.	SHOULD HAVE
FR1.8	The system shall allow tourists to optionally create named profiles to save and revisit recommendation histories.	COULD HAVE

4.2 Module 2: Tourist Preference Collection (Chatbot Interface)
This module governs the conversational collection of tourist preferences via the AI-powered chatbot interface, which serves as the primary user interaction point.
FR ID	Requirement	Priority
FR2.1	The system shall provide an interactive chatbot interface enabling tourists to input travel preferences in natural language.	MUST HAVE
FR2.2	The chatbot shall collect and extract the following preference parameters: budget range (RWF/USD), trip duration (days), travel interests (wildlife, culture, adventure, eco-tourism, MICE, history). 	MUST HAVE
FR2.3	The chatbot shall process user inputs using Natural Language Processing (NLP) techniques to extract structured preference features, even when inputs are conversationally phrased.	MUST HAVE
FR2.4	The chatbot shall provide real-time responses to user inputs within a defined response time threshold (see NFR-P2).  	MUST HAVE
FR2.5	The chatbot shall maintain contextual continuity throughout a conversation session, enabling follow-up questions and preference refinements without restarting input.	MUST HAVE
FR2.6	The chatbot shall request clarification when user inputs are ambiguous or insufficient to generate reliable recommendations, without degrading user experience.	MUST HAVE
FR2.7	The chatbot shall allow users to revise or update previously entered preferences within the same session without restarting the interaction.	MUST HAVE
FR2.8	The chatbot shall retain full conversation history for each session, enabling users to scroll and review prior exchanges within the same session.	SHOULD HAVE
FR2.9	The chatbot shall support input in English. Kinyarwanda language support is identified as a future enhancement.	SHOULD HAVE
FR2.10	The chatbot shall provide guided prompts and example inputs for first-time users to reduce entry barriers.	SHOULD HAVE

4.3 Module 3: AI Recommendation Engine
This module governs the machine learning processing pipeline that transforms tourist preference inputs into ranked, personalized tourism recommendations. This is the core technical module directly linked to all five specific objectives of the project.
FR ID	Requirement	Priority
FR3.1	The system shall implement a hybrid recommendation approach combining content-based filtering (destination attribute matching) and collaborative filtering (behavioral similarity) to generate personalized recommendations.	MUST HAVE
FR3.2	The AI engine shall analyze extracted tourist preference features (budget, duration, interests ) against the tourism dataset to identify the most suitable destinations.	MUST HAVE
FR3.3	The system shall generate a ranked list of personalized tourism recommendations, assigning each destination a suitability score expressed in percentage form (0–100%), enabling tourists to compare options easily.	MUST HAVE
FR3.4	The system shall present a minimum of three and a maximum of ten ranked recommendations per query, with associated suitability scores, destination descriptions, activity summaries, and category labels.	MUST HAVE
FR3.5	The AI model shall be trained on a structured dataset of Rwanda's tourist attractions including Volcanoes National Park, Nyungwe Forest National Park, Akagera National Park, Lake Kivu, genocide memorial sites, and other key destinations with associated attributes (category, estimated cost, duration, activity types, location).	MUST HAVE
FR3.6	The system shall apply pre-trained machine learning models where applicable (transfer learning) to enhance recommendation accuracy and system efficiency, particularly when training dataset volume is limited.	MUST HAVE
FR3.7	The AI engine shall be capable of generating relevant recommendations even when users provide partial preference data, applying intelligent default assumptions based on common tourist profiles.	MUST HAVE
FR3.8	The system shall support continuous model retraining using accumulated user feedback and interaction data to improve recommendation accuracy over time.	SHOULD HAVE

4.4 Module 4: Tourism Dataset Management
This module governs the curation, versioning, and maintenance of the structured tourism dataset that forms the exclusive knowledge base of the AI recommendation engine. The dataset is a flat-file resource (CSV/JSON)  it is NOT stored in the MySQL database. The MySQL database is reserved solely for user management as specified in Module 1.
FR ID	Requirement	Priority
FR4.1	The system shall maintain a structured tourism dataset (CSV/JSON flat file) containing records for all supported Rwandan tourist attractions, including: name, category, geographic location, estimated costs, duration range, activities offered, and accessibility notes. This dataset is the sole data source for AI recommendation inference.	MUST HAVE
FR4.2	The AI recommendation engine shall load the tourism dataset into memory at application startup and use it exclusively for all recommendation inference no database queries shall be issued during recommendation generation.	MUST HAVE
FR4.3	The system shall support dataset versioning: each dataset file shall carry a version identifier, creation date, and record count. The active dataset version used by the running model shall be logged and visible to the Administrator.	MUST HAVE
FR4.4	The Administrator shall be able to update the tourism dataset by replacing or appending to the CSV/JSON source file. After an update, the system shall trigger a model retraining cycle and reload the updated dataset into memory.	MUST HAVE
FR4.5	The system shall validate the structure and completeness of any new dataset file before accepting it, rejecting uploads with missing required fields, invalid data types, or duplicate attraction records.	MUST HAVE
FR4.6	The Administrator shall be able to export the current active dataset in CSV format for review, backup, or external analysis.	SHOULD HAVE
FR4.7	The system shall maintain a dataset change log recording who uploaded each dataset version, when, and a summary of added/modified/removed records.	SHOULD HAVE



4.5 Module 5: Recommendation Display and Output
This module governs the presentation layer through which personalized recommendations are delivered to tourists, ensuring clarity, comparability, and actionability.
FR ID	Requirement	Priority
FR5.1	The system shall display recommendations as visually structured destination cards, each clearly showing: destination name, suitability score (%), category, location, estimated cost, duration, and a brief activity summary.	MUST HAVE
FR5.2	Recommendations shall be ranked in descending order of suitability score and clearly numbered (Rank 1 = highest suitability) to enable easy comparison and decision-making.	MUST HAVE
FR5.3	The system shall present recommendation output in a user-friendly, non-technical format accessible to tourists with basic digital literacy.	MUST HAVE
FR5.4	The system shall allow tourists to expand individual destination cards to view detailed attraction information, including images, access directions, and activity descriptions.	SHOULD HAVE
FR5.5	The system shall allow tourists to request an updated set of recommendations by modifying their preferences within the active session.	MUST HAVE

4.6 Module 6: Feedback and Session Management
This module governs the collection of user feedback on recommendations and the management of session data, which feeds the continuous improvement cycle of the AI model.
FR ID	Requirement	Priority
FR6.1	The system shall prompt tourists to submit ratings (1–5 stars) and optional text feedback on the relevance and quality of received recommendations.	MUST HAVE
FR6.2	All user interactions, preference inputs, recommendation outputs, suitability scores, and feedback ratings shall be stored with session timestamps for  model evaluation and analytics.	MUST HAVE
FR6.3	The system shall generate session-level analytics reports for administrators, including query volumes, average recommendation scores, top recommended destinations, and user satisfaction ratings.	SHOULD HAVE
FR6.4	Accumulated feedback data shall be used to trigger and inform periodic model retraining cycles, with model performance tracked across versions.	SHOULD HAVE
FR6.5	The system shall allow registered tourists to access their recommendation history from previous sessions.	COULD HAVE

 
5. Non-Functional Requirements
Non-functional requirements define the quality attributes, operational constraints, and performance standards that the AITS must satisfy across all functional modules. These requirements are directly linked to the project's objective of building an efficient, reliable, and user-adoptable system.
5.1 Performance Requirements
NFR ID	Requirement	Measurable Criterion
NFR-P1	Chatbot response time for conversational interactions	≤ 3 seconds per user message
NFR-P2	AI recommendation generation time from preference submission to result display	≤ 8 seconds per recommendation query
NFR-P3	Web application initial page load time	≤ 3 seconds on 5 Mbps connection
NFR-P4	API response time for tourism database queries	95th percentile ≤ 500 ms
NFR-P5	Concurrent active user sessions supported without performance degradation	Minimum 100 simultaneous users
NFR-P6	AI model recommendation accuracy (measured by precision@k during evaluation)	≥ 75% precision on test dataset
NFR-P7	AI model training/retraining completion time	≤ 30 minutes for full retraining cycle

5.2 Reliability and Availability
NFR ID	Requirement	Measurable Criterion
NFR-R1	System uptime excluding planned maintenance windows	≥ 99% monthly availability
NFR-R2	Mean Time to Recovery (MTTR) for critical system failures	≤ 4 hours with documented recovery procedure
NFR-R3	Database backup frequency and retention	Automated daily backup; 30-day minimum retention
NFR-R4	System behavior upon AI model or database failure	Graceful degradation with user-facing error messages; no data loss
NFR-R5	Data integrity assurance across all database operations	Zero data corruption incidents; transactional integrity enforced



5.3 Security Requirements
NFR ID	Requirement
NFR-S1	All web and API communications shall use HTTPS with TLS 1.2 or higher. HTTP traffic shall be automatically redirected to HTTPS.
NFR-S2	Administrator passwords shall be hashed using bcrypt (minimum cost factor 10) and salted before storage. Plaintext passwords shall never be stored or transmitted.
NFR-S3	All authentication tokens (JWT) shall have a maximum validity of 8 hours and shall be invalidated on logout or role change.
NFR-S4	The system shall implement input validation and parameterized queries on all database interactions to prevent SQL injection and Cross-Site Scripting (XSS) attacks.
NFR-S5	The system shall maintain a complete, immutable audit log of all sensitive operations: administrator logins, data modifications, model retraining triggers, and configuration changes.
NFR-S6	Tourist interaction data (session data, IP addresses, preference inputs) shall be anonymized or pseudonymized in compliance with Rwanda Law No. 058/2021 on Personal Data Protection and Privacy.
NFR-S7	The hosting environment shall implement firewall protection to restrict unauthorized access. Regular automated security patches shall be applied to the server OS and dependencies.
NFR-S8	OWASP Top Ten (2021) security vulnerabilities shall be addressed during development and verified through security review before production deployment.

5.4 Usability Requirements
NFR-U1: The chatbot interface shall be operable by first-time users without prior training or reference to a user manual, using in-interface guidance, example prompts, and intuitive conversational flows.
NFR-U2: The system shall present recommendation outputs, suitability scores, and destination information using plain, non-technical language. No ML/AI jargon shall appear in tourist-facing views.
NFR-U3: The web interface shall be fully responsive and functional across standard desktop browsers (Chrome, Firefox, Edge, Safari) and mobile browsers (Android 10+, iOS 13+) without separate native application installation.
NFR-U4: All interactive elements (chatbot input field, send button, destination cards, feedback controls) shall meet WCAG 2.1 Level AA accessibility standards, including sufficient color contrast and keyboard navigability.
NFR-U5: The system shall provide meaningful error messages when user inputs cannot be processed or when the system encounters an error, guiding users toward resolution rather than displaying technical stack traces.
NFR-U6: The mobile interface shall be fully operable using a single thumb on standard smartphone screens (5–6.7 inch diagonal), with touch targets of minimum 44×44 pixels.

5.5 Scalability and Maintainability
NFR-M1: The system architecture shall support horizontal scaling of the application server to accommodate growing concurrent user loads without architectural redesign.
NFR-M2: The tourism database shall support the addition of new attraction records and attribute categories without structural schema changes, using extensible data models.
NFR-M3: All configuration parameters (recommendation thresholds, model parameters, session timeouts, response time limits) shall be stored in environment variables or a configuration database — never hard-coded in source code.
NFR-M4: The AI model component shall be independently replaceable or upgradable (modular ML pipeline) without requiring changes to the chatbot interface or database layer.
NFR-M5: The backend codebase shall maintain a minimum test coverage of 70% for core business logic (recommendation engine, preference extraction, data access layer), verified through automated unit and integration tests.
NFR-M6: System components shall be containerizable (Docker-compatible) to facilitate deployment, migration, and environment parity between development, staging, and production.
5.6 Compatibility Requirements
NFR-C1: The system shall function correctly on all major modern web browsers: Google Chrome 110+, Mozilla Firefox 110+, Microsoft Edge 110+, and Apple Safari 16+.
NFR-C2: The system shall run on standard server environments including Ubuntu 22.04 LTS with Python 3.10+ and Node.js 18+ runtimes.
NFR-C3: The MySQL 8.0 database shall be compatible with standard cloud-hosted relational database services (e.g., AWS RDS, Azure Database for MySQL).
 
6. External Interface Requirements
6.1 User Interfaces
Chatbot Web Interface: Responsive single-page web application with a conversational chatbot panel on one side and a dynamic recommendation display panel on the other. Supports viewport widths from 375px (mobile) to 1920px (full HD desktop). No browser plugins required.
Tourist-Facing Views: Simplified, visually engaging interface displaying destination cards with suitability scores, category icons, cost estimates, and brief descriptions. No administrative controls visible.
Administrator Dashboard: Secure admin panel for attraction CRUD operations, dataset management, model performance monitoring, session analytics, and audit log review. Accessible only after authenticated login.
6.2 Software Interfaces
Interface	Technology	Purpose
REST API	Node.js/Express — JSON over HTTPS	Exposes endpoints for chatbot, recommendation engine, and admin operations
AI/ML Processing	Python with Scikit-learn, Pandas, NumPy	Recommendation model training, inference, and preference feature extraction
User DB Interface	MySQL 8.0 via ORM (SQLAlchemy/Sequelize)	User authentication, session management, and audit logging ONLY. No tourism data stored here.
Dataset File Interface	CSV/JSON flat file (pandas/json loader)	Tourism attraction records loaded into memory for ML inference. No DB involvement.
NLP Processing	Python NLP libraries (spaCy / NLTK) or pre-trained transformer API	Natural language preference extraction from chatbot inputs
Email Service	SMTP / SendGrid API	Password reset and administrator notifications

6.3 Communication Interfaces
•	HTTPS (Port 443, TLS 1.2 minimum) for all web and API communications
•	SMTP or third-party email API (e.g., SendGrid) for administrator account management emails
•	RESTful JSON API responses for all client-server interactions
•	WebSocket support for real-time chatbot response streaming (optional enhancement for improved UX)
 
7. Use Cases
7.1 Use Case Summary
UC#	Use Case	Primary Actor(s)	Modules Involved
UC-01	Access Chatbot Interface	Tourist / Local Traveler	User Management
UC-02	Input Travel Preferences	Tourist / Local Traveler	Preference Collection (Chatbot)
UC-03	Receive Personalized Recommendations	Tourist / Local Traveler	AI Recommendation Engine, Display
UC-04	Refine Preferences and Re-query	Tourist / Local Traveler	Preference Collection, AI Engine
UC-05	Submit Recommendation Feedback	Tourist / Local Traveler	Feedback & Session Management
UC-06	Manage Tourist Attractions (CRUD)	System Administrator	Tourism Data Management
UC-07	Monitor System Performance	System Administrator	Feedback & Session Management
UC-08	Manage User Accounts	System Administrator	User Management
UC-09	Trigger AI Model Retraining	System Administrator	AI Recommendation Engine
UC-10	Export Tourism Data Reports	System Administrator	Tourism Data Management

7.2 Detailed Use Case: UC-03 — Receive Personalized Recommendations
Use Case Element	Description
Use Case ID	UC-03
Use Case Name	Receive Personalized Travel Recommendations
Actor(s)	Tourist, Local Traveler
Preconditions	User has accessed the chatbot interface. User has submitted sufficient travel preference data (budget, duration, at least one interest category).
Main Flow	1. User submits preferences via the chatbot interface (natural language input). 2. System validates and extracts structured preference features via NLP processing. 3. AI recommendation engine processes features against tourism dataset using hybrid filtering. 4. System generates ranked list of 3–10 personalized destination recommendations with suitability scores (%). 5. Results displayed as structured destination cards in descending score order. 6. User reviews recommendations and may expand cards for detailed information. 7. System prompts user to provide feedback rating.
Alternative Flow	If preference input is insufficient: System asks targeted clarifying questions before proceeding to recommendation generation. If AI engine times out: System displays a graceful error message and suggests the user retry the query.
Postconditions	Personalized recommendations displayed with suitability scores. Session interaction data stored for analytics and model improvement.
Business Rules	Suitability scores expressed as percentages (0–100%). Minimum 3 recommendations always returned. Recommendation results must include disclaimer that they are AI-generated suggestions, not guaranteed itineraries.

 
8. Data Requirements
8.1 Data Architecture Overview
The AITS uses a strictly separated two-store architecture. The MySQL database manages users only. The tourism dataset (CSV/JSON flat file) is the sole data source for AI recommendation inference. These two stores have completely separate roles and never overlap in function.

8.1.1 MySQL Database:  User Management Entities Only
The following entities are stored in MySQL 8.0. None of these entities are accessed during recommendation generation.
DB Entity (MySQL)	Key Attributes and Purpose
AdminUser	admin_id (PK), full_name, email (UNIQUE), password_hash (bcrypt), role, is_active, last_login, created_at. PURPOSE: Authentication and admin access control only.
UserSession	session_id (PK), user_type (tourist/local_traveler/guest), session_start, session_end, ip_address (hashed), device_type, jwt_token_hash, created_at. PURPOSE: Session tracking and JWT token management only.
AuditLog	log_id (PK), actor_id (FK AdminUser), action, entity_type, entity_id, old_value, new_value, ip_address, timestamp. Immutable. PURPOSE: Security and compliance audit trail only.
DatasetVersion	version_id (PK), version_name, file_path, record_count, uploaded_by (FK AdminUser), uploaded_at, is_active, validation_status. PURPOSE: Tracks which dataset file is currently loaded for ML inference.

8.1.2 Tourism Dataset: AI Recommendation Records (Flat File Only, NOT in DB)
The following data lives in a versioned CSV/JSON file loaded into application memory at startup for ML inference. It is never stored in or queried from MySQL.
Dataset Record (CSV/JSON)	Fields and Purpose
TouristAttraction	attraction_id, name, category, province, location_desc, cost_low_usd, cost_high_usd, min_duration_hrs, max_duration_hrs, activities (pipe-separated), interest_tags, description. Loaded into memory at runtime sole input to ML recommendation engine.
PreferenceInput (runtime only)	NOT stored anywhere. Extracted per session in memory: budget_min, budget_max, duration_days, interests[], accommodation_type, party_size, raw_text. Discarded after recommendation response is returned.
RecommendationOutput (runtime only)	NOT stored anywhere. Generated per session in memory: [{attraction_id, name, suitability_score (%), rank, matched_reasons}]. Returned to frontend then discarded.
Feedback Log (flat file)	session_id (anonymized), rating (1-5), comment_text, submitted_at. Appended to a flat log file on disk for periodic model retraining. NOT stored in MySQL.
ModelMetadata (JSON file)	model_id, version, training_date, dataset_version, precision_at_k, recall_at_k, f1_score, is_active, model_file_path. Stored as a JSON sidecar file alongside the model artifact. NOT in MySQL.

8.2 Data Retention Policy
Retention rules are defined separately for the MySQL database and the dataset/model file system:
•	MySQL DB: User sessions and access logs: 12 months (anonymized thereafter per Rwanda Law No. 058/2021)
•	MySQL DB: Audit logs: 36 months minimum (regulatory compliance)
•	MySQL DB: Administrator accounts: Retained for 12 months post-deactivation, then anonymized
•	Dataset files: Tourism attraction dataset versions: All versions retained indefinitely for model traceability
•	Dataset files: Feedback log files (for retraining): 24 months
•	Model artifacts:  AI model versions and metadata: Indefinite (version control archive)
•	Runtime data: PreferenceInput and RecommendationOutput: Not persisted; discarded immediately after each session response
 
9. System Constraints
9.1 Technical Constraints
•	The system requires active internet connectivity; no offline functionality is supported in the current version.
•	AI recommendation accuracy is bounded entirely by the quality, completeness, and currency of the tourism dataset CSV/JSON file. Poor or outdated dataset content will directly degrade recommendation relevance, no live data source compensates for this.
•	The tourism dataset is loaded into application memory at startup; very large datasets (10,000+ records) may require increased server RAM allocation to maintain NFR-P2 response time targets.
•	The MySQL database is used exclusively for user management. Any attempt to store tourism attraction data in the database is an architectural violation and must be prevented at the application layer.
•	NLP-based preference extraction relies on trained models; unusual or highly colloquial phrasing may reduce feature extraction accuracy, leading to less relevant recommendations.
•	Model retraining requires the application to reload the updated dataset into memory; this must be scheduled during low-traffic windows to avoid response time degradation.
•	Scikit-learn-based ML models have memory and CPU constraints; concurrent retraining jobs require dedicated server resources separate from the inference process.
9.2 Business Constraints
•	The system must not handle financial transactions, bookings, or reservations  it is a recommendation and decision-support tool only.
•	All AI-generated recommendations shall include a clear disclaimer stating they are algorithmically generated suggestions and not guaranteed travel plans.
•	The system must be operable by tourists with basic smartphone or web literacy without dedicated IT support.
•	Tourism data must reflect real and accurate pricing, availability, and accessibility conditions for Rwanda, inaccurate data constitutes a reputational and user experience risk.
9.3 Regulatory and Compliance Constraints
•	Personal data handling (session data, IP addresses, preference inputs) must comply with Rwanda Law No. 058/2021 on Personal Data Protection and Privacy.
•	Electronic communications infrastructure must comply with RURA (Rwanda Utilities Regulatory Authority) regulations.
•	Travel recommendations provided by the AI system shall include disclaimers and shall not replace professional travel agency or licensed guide services.
 
10. Requirement Traceability Matrix (RTM)
The following matrix maps each functional and non-functional requirement to the specific project objective it supports, ensuring complete coverage of all stated goals.

FR / NFR ID	Requirement Summary	Module	Specific Objective Addressed
FR1.1–1.8	User access, authentication, RBAC, session management	User Management	SO1 (system accessibility for all user types)
FR2.1–2.10	Natural language preference collection, NLP extraction, chatbot UX	Preference Collection	SO1 (analyze planning process), SO2 (collect tourist preference data)
FR3.1–3.11	Hybrid ML recommendation, suitability scoring, model training/optimization	AI Recommendation Engine	SO3 (select algorithms), SO4 (train & optimize AI model), SO5 (present scored recommendations)
FR4.1–4.7	Tourism data CRUD, dataset management, data exports	Tourism Data Management	SO2 (prepare tourism datasets)
FR5.1–5.6	Recommendation display, destination cards, suitability scores	Recommendation Display	SO5 (present recommendations with % suitability scores)
FR6.1–6.5	Feedback collection, session analytics, model retraining triggers	Feedback & Session Management	SO4 (optimize AI model with feedback)
NFR-P1–P7	Response time, concurrency, accuracy targets	All Modules	SO4 (system efficiency), SO5 (planning efficiency)
NFR-R1–R5	Availability, backup, graceful failure	All Modules	All objectives (system reliability)
NFR-S1–S8	HTTPS, bcrypt, JWT, SQL injection prevention, audit log	All Modules	SO1 (data privacy compliance)
NFR-U1–U6	Usability, accessibility, plain language output	All Modules	SO1 (tourist-facing usability), SO5 (ease of decision-making)
NFR-M1–M6	Scalability, modular ML pipeline, test coverage	All Modules	SO3 (maintainable algorithm selection), SO4 (deployable system)

11. Future Enhancements
The following features are explicitly out of scope for the current version but are recommended for subsequent development phases:
•	Kinyarwanda Language Interface: Full localization of the chatbot and recommendation display to improve adoption among Rwandan tourists with limited English proficiency.
•	Real-Time Booking Integration: Integration with RDB-accredited booking APIs to enable direct tour, accommodation, and activity reservations from within the recommendation interface.
•	Mobile Native Application: Dedicated Android and iOS applications for improved performance, offline preference caching, and push notification support.
•	Advanced ML Models: Implementation of deep learning approaches (e.g., neural collaborative filtering, transformer-based preference models) for improved recommendation accuracy at scale.
•	Multi-Destination Itinerary Generation: AI-powered generation of multi-day, multi-destination travel itineraries with optimized routing and day-by-day activity planning.
•	Real-Time Tourism Data Integration: Automated API feeds from RDB for live attraction pricing, availability, and event calendars to keep dataset perpetually current.
•	Image-Based Destination Discovery: Integration of visual search allowing tourists to upload inspiration images and receive matching Rwanda destination recommendations.
•	Social Sharing and Community Features: Ability for tourists to share recommendation results, post travel reviews, and view aggregated community ratings.
12. Definitions, Acronyms and Abbreviations
Term / Acronym	Definition
SRSD	Software Requirements Specification Document
AITS	AI Travel System — the system described in this document
AI	Artificial Intelligence: technology enabling systems to simulate human intelligence
ML	Machine Learning: subset of AI that enables systems to learn from data
NLP	Natural Language Processing: AI capability to understand and process human language
RBAC	Role-Based Access Control: permissions governed by assigned user roles
FR	Functional Requirement
NFR	Non-Functional Requirement
API	Application Programming Interface
TAM	Technology Acceptance Model
CBF	Content-Based Filtering: recommendation based on item attributes
CF	Collaborative Filtering: recommendation based on user behavioral similarity
RDB	Rwanda Development Board
SLA	Service Level Agreement: defined performance and availability targets
JWT	JSON Web Token: used for stateless authentication sessions
CRUD	Create, Read, Update, Delete — fundamental database operations
HTTPS	HyperText Transfer Protocol Secure

13. References
•	IEEE Std 830-1998: IEEE Recommended Practice for Software Requirements Specifications
•	IEEE Std 29148-2018: Systems and Software Engineering — Life Cycle Processes Requirements Engineering
•	Ricci, F., Rokach, L., & Shapira, B. (2018). Recommender Systems Handbook. Springer
•	Rwanda Development Board (RDB, 2024). Rwanda Annual Tourism Report. Kigali, Rwanda
•	UNWTO (2024). Tourism Highlights 2024 Edition. Madrid: World Tourism Organization
•	OWASP Top Ten (2021). Web Application Security Risks. Open Web Application Security Project
•	Rwanda Law No. 058/2021 on Personal Data Protection and Privacy
 

 
12. Appendices
Appendix A: Rwanda Key Tourism Destinations — Initial Dataset Reference
Destination	Category	Province	Key Activities
Volcanoes National Park	Wildlife / Eco-Tourism	Northern Province	Gorilla trekking, golden monkey tracking, Dian Fossey tomb hike
Nyungwe Forest National Park	Wildlife / Eco-Tourism	Southern Province	Chimpanzee trekking, canopy walk, bird watching
Akagera National Park	Wildlife / Safari	Eastern Province	Big Five safari, boat tours on Lake Ihema, bird watching
Lake Kivu	Leisure / Adventure	Western Province	Beach relaxation, kayaking, island tours, water sports
Kigali Genocide Memorial	Cultural / Historical	Kigali City	Memorial tour, museum visit, guided historical education
Kigali City	Urban / MICE	Kigali City	City tours, MICE events, museums, cuisine, nightlife
Musanze Caves	Adventure / Cultural	Northern Province	Cave exploration, cultural demonstrations, lava tube walks
Inema Arts Center	Cultural / Arts	Kigali City	Contemporary African art, cultural workshops, gallery tours

Appendix B: Agile Sprint Plan Summary
Sprint	Focus Area	Key Deliverables	FRs Addressed
Sprint 1	Requirements & Foundation	Stakeholder interviews, tourism dataset collection, system architecture design, database schema	FR4.1, FR4.2, FR4.5
Sprint 2	Core AI Engine	ML algorithm selection, model training, hybrid recommendation pipeline, suitability scoring	FR3.1–FR3.7
Sprint 3	Integration & Interface	Chatbot UI, NLP preference extraction, AI-chatbot integration, recommendation display	FR2.1–FR2.10, FR5.1–FR5.5
Sprint 4	Testing & Pilot Deployment	Usability testing, model refinement, performance benchmarking, security review, pilot launch	All FRs, All NFRs