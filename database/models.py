from sqlalchemy import Column, Integer, BigInteger, Float, String, ForeignKey
from database.database import Base


class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    telegram_id = Column(BigInteger, unique=True, index=True)
    username = Column(String, nullable=True)
    full_name = Column(String, nullable=True)
    role = Column(String, default="packer")  # admin, accountant, logist, warehouse_manager, packer


class Transaction(Base):
    __tablename__ = 'transactions'

    id = Column(Integer, primary_key=True)
    type = Column(String)  # расход, приход
    category = Column(String)
    subcategory = Column(String, nullable=True)
    date = Column(String)
    amount = Column(Integer)
    comment = Column(String, nullable=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True)


class LogisticsRecord(Base):
    __tablename__ = 'logistics'

    id = Column(Integer, primary_key=True)
    date = Column(String)
    marketplace = Column(String)
    client_ip = Column(String)
    boxes_count = Column(Integer)
    pallets_count = Column(Integer)
    driver = Column(String)
    driver_pay = Column(Integer)
    client_price = Column(Integer)
    tax = Column(Integer)
    profit = Column(Integer)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True)


class LoaderRecord(Base):
    __tablename__ = 'loaders'

    id = Column(Integer, primary_key=True)
    date = Column(String)
    loader_name = Column(String)
    client_ip = Column(String)
    work_type = Column(String)
    pallets_count = Column(Integer, nullable=True)
    start_time = Column(String)
    end_time = Column(String)
    hours = Column(Integer)
    fot = Column(Integer)
    client_price = Column(Integer)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True)


class ScheduleRecord(Base):
    __tablename__ = 'schedule'

    id = Column(Integer, primary_key=True)
    date = Column(String)
    employee_name = Column(String)
    start_time = Column(String)
    end_time = Column(String)
    hours = Column(Integer)
    rate = Column(Integer)
    fot = Column(Integer)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True)


class PackingRecord(Base):
    __tablename__ = 'packing'

    id = Column(Integer, primary_key=True)
    date = Column(String)
    employee_name = Column(String)
    client_ip = Column(String)
    item_type = Column(String)
    count = Column(Integer)
    price_per_item = Column(Float)
    revenue = Column(Float)
    defect_count = Column(Integer)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True)
