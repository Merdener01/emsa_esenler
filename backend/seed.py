"""
Seed script: populates the database with a Python journey tree.
Run: python seed.py
"""
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.models import Base, TemplateNode, NodeType, GateRule

DATABASE_URL = os.environ["DATABASE_URL"]

engine = create_async_engine(DATABASE_URL, echo=False)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def create_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def seed():
    async with SessionLocal() as db:
        # ------------------------------------------------------------------
        # Python journey — Katman 2
        # ------------------------------------------------------------------
        # Tree shape:
        #
        # [diagnostic] Seviye Testi
        #   └── [stage] Python Temelleri
        #         ├── [video] Değişkenler ve Veri Tipleri
        #         ├── [video] Koşullar (if/elif/else)
        #         └── [video] Döngüler (for/while)
        #               └── [stage] Temel Python Rozetini Al  (badge_reward)
        #                     ├── [video] Fonksiyonlar
        #                     ├── [video] Listeler ve Sözlükler
        #                     └── [video] Dosya İşlemleri
        #                           └── [stage] Orta Seviye Python Rozetini Al
        #                                 └── [sales_module] Platform Satışı Eğitimi
        #                                     (required_badge: python_intermediate)

        # 1. Diagnostic — questions embedded in config
        diag = TemplateNode(
            journey_key="python",
            layer=2,
            parent_id=None,
            type=NodeType.diagnostic,
            title="Seviye Testi",
            title_en="Level Assessment",
            position=0,
            gate=GateRule.diagnostic_complete,
            subtopic=None,
            config={
                "questions": [
                    {
                        "id": "dq1",
                        "subtopic": "python_variables",
                        "difficulty": 1,
                        "prompt": "Python'da bir değişkene değer atamak için hangi sözdizimi kullanılır?",
                        "options": [
                            {"key": "a", "text": "int x = 5", "correct": False},
                            {"key": "b", "text": "x = 5", "correct": True},
                            {"key": "c", "text": "var x = 5", "correct": False},
                            {"key": "d", "text": "x := 5", "correct": False},
                        ],
                    },
                    {
                        "id": "dq2",
                        "subtopic": "python_conditionals",
                        "difficulty": 1,
                        "prompt": "Aşağıdaki Python kodu çalıştırıldığında ne yazdırır?\n\nx = 10\nif x > 5:\n    print('büyük')\nelse:\n    print('küçük')",
                        "options": [
                            {"key": "a", "text": "küçük", "correct": False},
                            {"key": "b", "text": "büyük", "correct": True},
                            {"key": "c", "text": "10", "correct": False},
                            {"key": "d", "text": "Hata verir", "correct": False},
                        ],
                    },
                    {
                        "id": "dq3",
                        "subtopic": "python_loops",
                        "difficulty": 1,
                        "prompt": "for i in range(3): print(i) kodu kaç satır çıktı üretir?",
                        "options": [
                            {"key": "a", "text": "2", "correct": False},
                            {"key": "b", "text": "3", "correct": True},
                            {"key": "c", "text": "4", "correct": False},
                            {"key": "d", "text": "1", "correct": False},
                        ],
                    },
                    {
                        "id": "dq4",
                        "subtopic": "python_functions",
                        "difficulty": 2,
                        "prompt": "Python'da bir fonksiyon tanımlamak için hangi anahtar kelime kullanılır?",
                        "options": [
                            {"key": "a", "text": "function", "correct": False},
                            {"key": "b", "text": "func", "correct": False},
                            {"key": "c", "text": "def", "correct": True},
                            {"key": "d", "text": "fn", "correct": False},
                        ],
                    },
                    {
                        "id": "dq5",
                        "subtopic": "python_collections",
                        "difficulty": 2,
                        "prompt": "Python'da liste (list) ile sözlük (dict) arasındaki temel fark nedir?",
                        "options": [
                            {"key": "a", "text": "Liste sıralıdır, sözlük değildir", "correct": False},
                            {"key": "b", "text": "Liste indeksle, sözlük anahtar-değer çiftleriyle erişilir", "correct": True},
                            {"key": "c", "text": "Sözlük değiştirilemez (immutable)", "correct": False},
                            {"key": "d", "text": "Hiçbir fark yok", "correct": False},
                        ],
                    },
                    {
                        "id": "dq6",
                        "subtopic": "python_files",
                        "difficulty": 2,
                        "prompt": "Python'da bir dosyayı okumak için hangi mod kullanılır?",
                        "options": [
                            {"key": "a", "text": "'w'", "correct": False},
                            {"key": "b", "text": "'a'", "correct": False},
                            {"key": "c", "text": "'r'", "correct": True},
                            {"key": "d", "text": "'x'", "correct": False},
                        ],
                    },
                ]
            },
        )
        db.add(diag)
        await db.flush()

        # 2. Stage: Python Temelleri
        stage1 = TemplateNode(
            journey_key="python",
            layer=2,
            parent_id=diag.id,
            type=NodeType.stage,
            title="Python Temelleri",
            title_en="Python Basics",
            position=0,
            gate=GateRule.completion,
            config={},
        )
        db.add(stage1)
        await db.flush()

        # 3. Video nodes under stage1
        v1 = TemplateNode(
            journey_key="python",
            layer=2,
            parent_id=stage1.id,
            type=NodeType.video,
            title="Değişkenler ve Veri Tipleri",
            title_en="Variables and Data Types",
            position=0,
            gate=GateRule.quiz_2of3,
            subtopic="python_variables",
            config={},
        )
        v2 = TemplateNode(
            journey_key="python",
            layer=2,
            parent_id=stage1.id,
            type=NodeType.video,
            title="Koşullar (if/elif/else)",
            title_en="Conditionals",
            position=1,
            gate=GateRule.quiz_2of3,
            subtopic="python_conditionals",
            config={},
        )
        v3 = TemplateNode(
            journey_key="python",
            layer=2,
            parent_id=stage1.id,
            type=NodeType.video,
            title="Döngüler (for/while)",
            title_en="Loops",
            position=2,
            gate=GateRule.quiz_2of3,
            subtopic="python_loops",
            config={},
        )
        db.add_all([v1, v2, v3])
        await db.flush()

        # 4. Badge milestone after loops
        badge_stage1 = TemplateNode(
            journey_key="python",
            layer=2,
            parent_id=v3.id,
            type=NodeType.stage,
            title="Temel Python Rozetini Kazan",
            title_en="Earn Python Basics Badge",
            position=0,
            gate=GateRule.completion,
            badge_reward="python_basics",
            config={},
        )
        db.add(badge_stage1)
        await db.flush()

        # 5. Intermediate video nodes
        v4 = TemplateNode(
            journey_key="python",
            layer=2,
            parent_id=badge_stage1.id,
            type=NodeType.video,
            title="Fonksiyonlar",
            title_en="Functions",
            position=0,
            gate=GateRule.quiz_2of3,
            subtopic="python_functions",
            config={},
        )
        v5 = TemplateNode(
            journey_key="python",
            layer=2,
            parent_id=badge_stage1.id,
            type=NodeType.video,
            title="Listeler ve Sözlükler",
            title_en="Lists and Dictionaries",
            position=1,
            gate=GateRule.quiz_2of3,
            subtopic="python_collections",
            config={},
        )
        v6 = TemplateNode(
            journey_key="python",
            layer=2,
            parent_id=badge_stage1.id,
            type=NodeType.video,
            title="Dosya İşlemleri",
            title_en="File Operations",
            position=2,
            gate=GateRule.quiz_2of3,
            subtopic="python_files",
            config={},
        )
        db.add_all([v4, v5, v6])
        await db.flush()

        # 6. Intermediate badge milestone
        badge_stage2 = TemplateNode(
            journey_key="python",
            layer=2,
            parent_id=v6.id,
            type=NodeType.stage,
            title="Orta Seviye Python Rozetini Kazan",
            title_en="Earn Python Intermediate Badge",
            position=0,
            gate=GateRule.completion,
            badge_reward="python_intermediate",
            config={},
        )
        db.add(badge_stage2)
        await db.flush()

        # 7. Sales module — badge-gated
        sales = TemplateNode(
            journey_key="python",
            layer=2,
            parent_id=badge_stage2.id,
            type=NodeType.sales_module,
            title="Freelance Python Geliştirici Olmak",
            title_en="Becoming a Freelance Python Developer",
            position=0,
            gate=GateRule.badge_required,
            required_badge="python_intermediate",
            subtopic="python_freelance",
            config={
                "platforms": ["Upwork", "Fiverr", "LinkedIn"],
            },
        )
        db.add(sales)
        await db.flush()

        await db.commit()
        print("✓ Seed tamamlandı — Python journey oluşturuldu")
        print(f"  Diagnostic node id: {diag.id}")


async def main():
    await create_tables()
    await seed()

if __name__ == "__main__":
    asyncio.run(main())
