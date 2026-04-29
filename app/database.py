from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from config.settings import DATABASE_CONFIG

Base = declarative_base()

engine = create_engine(
    f'sqlite:///{DATABASE_CONFIG["database"]}',
    echo=DATABASE_CONFIG['echo'],
    connect_args={'check_same_thread': False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    from .models import User, Document, BorrowRecord, Deposit, Reminder
    Base.metadata.create_all(bind=engine)
    print("数据库初始化完成！")
