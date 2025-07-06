from .. import db
from sqlalchemy import Column, Integer, String, ForeignKey, Text, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime

class School(db.Model):
    __tablename__ = 'schools'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    motto = Column(Text)
    logo_url = Column(Text)
    address = Column(Text)
    phone = Column(String(50))
    email = Column(String(255), unique=True)
    website = Column(Text)
    principal_name = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)
    def __repr__(self): return f'<School {self.name}>'

class Department(db.Model):
    __tablename__ = 'departments'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True)
    def __repr__(self): return f'<Department {self.name}>'

class City(db.Model):
    __tablename__ = 'cities'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    department_id = Column(Integer, ForeignKey('departments.id'), nullable=False)
    department = relationship('Department', backref=db.backref('cities', lazy='dynamic'))
    def __repr__(self): return f'<City {self.name}>'

class SchoolSetting(db.Model):
    __tablename__ = 'school_settings'
    school_id = Column(Integer, ForeignKey('schools.id', ondelete='CASCADE'), primary_key=True)
    setting_key = Column(String(100), primary_key=True)
    setting_value = Column(Text, nullable=False)
    school = relationship('School', backref=db.backref('settings', lazy='dynamic', cascade="all, delete-orphan"))
    def __repr__(self): return f'<SchoolSetting {self.school_id} - {self.setting_key}>'

class OrganizationalUnit(db.Model):
    __tablename__ = 'organizational_units'
    id = Column(Integer, primary_key=True) # Assuming autoincrement=True is default for primary_key=True if not specified.
    name = Column(String(100), unique=True, nullable=False)
    school_id = Column(Integer, ForeignKey('schools.id'), nullable=True)
    school = relationship('School', backref=db.backref('organizational_units', lazy='dynamic'))
    def __repr__(self): return f'<OrganizationalUnit {self.name}>'

class SiteSetting(db.Model):
    __tablename__ = 'site_setting'
    id = Column(Integer, primary_key=True) # Assuming autoincrement=True
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(Text, nullable=True) # Changed from db.Text for consistency
    description = Column(Text, nullable=True) # Changed from db.Text
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    def __repr__(self): return f'<SiteSetting {self.key}>'
