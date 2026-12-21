import sys
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.database import SessionLocal, engine, Base
from app.models.user import User, UserRole
from app.models.institution import Institution
from app.models.certificate import TrustedCertificate
from app.models.revocation import CertificateRevocation
from app.core.security import get_password_hash
from app.services.hmac_service import compute_certificate_hmac_for_record
from datetime import datetime

def seed_database():
    db = SessionLocal()
    try:
        # Create tables
        Base.metadata.create_all(bind=engine)
        print("Ensuring database tables exist...")

        # 1. Seed Users
        if db.query(User).count() == 0:
            print("Seeding initial users...")
            admin = User(
                email="admin@certiverify.com",
                full_name="System Administrator",
                hashed_password=get_password_hash("Admin@123"),
                role=UserRole.ADMIN,
                organization="CertiVerify Consortium",
                is_active=True
            )
            verifier = User(
                email="verifier@certiverify.com",
                full_name="Senior Registrar Verifier",
                hashed_password=get_password_hash("Verifier@123"),
                role=UserRole.VERIFIER,
                organization="Massachusetts Institute of Technology",
                approval_status="APPROVED",
                designation="Chief Registrar",
                is_active=True
            )
            student = User(
                email="student@certiverify.com",
                full_name="Alice Student",
                hashed_password=get_password_hash("Student@123"),
                role=UserRole.USER,
                organization="University Student",
                approval_status="APPROVED",
                is_active=True
            )
            db.add_all([admin, verifier, student])
            db.commit()
            print("Users seeded: admin@certiverify.com, verifier@certiverify.com, student@certiverify.com (password: Admin@123 / Verifier@123 / Student@123)")

        admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()

        # 2. Seed Institutions
        if db.query(Institution).count() == 0:
            print("Seeding institutions...")
            inst1 = Institution(
                code="MIT-USA",
                name="Massachusetts Institute of Technology",
                website="https://www.mit.edu",
                country="United States",
                state="Massachusetts",
                is_verified=True,
                contact_email="registrar@mit.edu"
            )
            inst2 = Institution(
                code="IIT-DELHI",
                name="Indian Institute of Technology Delhi",
                website="https://home.iitd.ac.in",
                country="India",
                state="Delhi",
                is_verified=True,
                contact_email="academics@iitd.ac.in"
            )
            inst3 = Institution(
                code="VTU-IND",
                name="Visvesvaraya Technological University",
                website="https://vtu.ac.in",
                country="India",
                state="Karnataka",
                is_verified=True,
                contact_email="registrar@vtu.ac.in"
            )
            inst4 = Institution(
                code="STANFORD",
                name="Stanford University",
                website="https://www.stanford.edu",
                country="United States",
                state="California",
                is_verified=True,
                contact_email="credentials@stanford.edu"
            )
            inst5 = Institution(
                code="OXFORD-UK",
                name="University of Oxford",
                website="https://www.ox.ac.uk",
                country="United Kingdom",
                state="Oxfordshire",
                is_verified=True,
                contact_email="degreeconferral@ox.ac.uk"
            )
            db.add_all([inst1, inst2, inst3, inst4, inst5])
            db.commit()
            print("Institutions seeded.")

        # Bind demo verifier to MIT-USA if not yet assigned
        demo_verifier = db.query(User).filter(User.email == "verifier@certiverify.com").first()
        mit_inst = db.query(Institution).filter(Institution.code == "MIT-USA").first()
        if demo_verifier and mit_inst and not demo_verifier.institution_id:
            demo_verifier.institution_id = mit_inst.id
            db.commit()

        # 3. Seed Trusted Certificates
        if db.query(TrustedCertificate).count() == 0:
            print("Seeding trusted certificates...")
            mit = db.query(Institution).filter(Institution.code == "MIT-USA").first()
            iit = db.query(Institution).filter(Institution.code == "IIT-DELHI").first()
            vtu = db.query(Institution).filter(Institution.code == "VTU-IND").first()
            stanford = db.query(Institution).filter(Institution.code == "STANFORD").first()
            oxford = db.query(Institution).filter(Institution.code == "OXFORD-UK").first()

            cert1 = TrustedCertificate(
                certificate_id="CERT-2024-8841",
                student_name="Alice Johnson",
                student_email="alice.j@alumni.mit.edu",
                institution_id=mit.id,
                course_name="Bachelor of Technology in Computer Science",
                degree_level="Undergraduate",
                graduation_year=2024,
                issue_date="2024-06-15",
                grade_or_marks="First Class with Distinction",
                qr_payload="certiverify://verify?cert_id=CERT-2024-8841",
                is_active=True
            )
            cert2 = TrustedCertificate(
                certificate_id="CERT-2023-1092",
                student_name="Rahul Sharma",
                student_email="rahul.s@alumni.iitd.ac.in",
                institution_id=iit.id,
                course_name="Master of Technology in Artificial Intelligence",
                degree_level="Postgraduate",
                graduation_year=2023,
                issue_date="2023-07-20",
                grade_or_marks="CGPA 9.4",
                qr_payload="certiverify://verify?cert_id=CERT-2023-1092",
                is_active=True
            )
            cert3 = TrustedCertificate(
                certificate_id="CERT-2022-7719",
                student_name="Rajesh Kumar",
                student_email="rajesh.k@vtu.ac.in",
                institution_id=vtu.id,
                course_name="Bachelor of Engineering in Information Science",
                degree_level="Undergraduate",
                graduation_year=2022,
                issue_date="2022-08-10",
                grade_or_marks="First Class",
                qr_payload="certiverify://verify?cert_id=CERT-2022-7719",
                is_active=False  # Revoked
            )
            cert4 = TrustedCertificate(
                certificate_id="CERT-2024-5501",
                student_name="Emily Davis",
                student_email="emily.d@cs.stanford.edu",
                institution_id=stanford.id,
                course_name="Bachelor of Science in Computer Science",
                degree_level="Undergraduate",
                graduation_year=2024,
                issue_date="2024-05-30",
                grade_or_marks="Distinction",
                qr_payload="certiverify://verify?cert_id=CERT-2024-5501",
                is_active=True
            )
            cert5 = TrustedCertificate(
                certificate_id="CERT-2024-3312",
                student_name="Michael Chen",
                student_email="m.chen@ox.ac.uk",
                institution_id=oxford.id,
                course_name="Master of Science in Software Engineering",
                degree_level="Postgraduate",
                graduation_year=2024,
                issue_date="2024-09-12",
                grade_or_marks="Grade A",
                qr_payload="certiverify://verify?cert_id=CERT-2024-3312",
                is_active=True
            )
            for cert_obj in (cert1, cert2, cert3, cert4, cert5):
                cert_obj.hmac_signature = compute_certificate_hmac_for_record(cert_obj)
            db.add_all([cert1, cert2, cert3, cert4, cert5])
            db.commit()

            # 4. Revocation Record for CERT-2022-7719
            print("Seeding revocation registry...")
            rev = CertificateRevocation(
                certificate_id=cert3.id,
                certificate_uid="CERT-2022-7719",
                reason="Disciplinary annulment: credential issued fraudulently or invalid after academic misconduct review.",
                authority_remarks="Annulled pursuant to Academic Senate Council directive ref #VTU-DISC-2023-88.",
                revoked_by_user_id=admin_user.id if admin_user else None,
                revoked_at=datetime(2023, 11, 15, 10, 30, 0)
            )
            db.add(rev)
            db.commit()
            print("Revocation record seeded.")

        print("Database seed complete successfully!")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()

