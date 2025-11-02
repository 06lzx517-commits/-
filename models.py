from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone

# 实例化一个 db 对象，我们稍后会在主应用文件中关联 Flask app
db = SQLAlchemy()

#1.皇帝表
class Emperor(db.Model):
    __tablename__ = 'emperors'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique = True, nullable=False)#用于注册
    display_name = db.Column(db.String(50), nullable=False)#用于用户给皇帝取名
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now(timezone.utc))
    #建立皇帝的一对多关系
    concubine_relations = db.relationship('EmperorConcubine', back_populates='emperor')

#2.妾室表
class Concubine(db.Model):
    __tablename__ = 'concubines'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique = True, nullable=False)
    title = db.Column(db.String(10), default='御女')
    personality_prompt = db.Column(db.Text, nullable=False)#ai扮演的性格
    unlock_requirement = db.Column(db.Integer, default=0)
    avatar_url = db.Column(db.String(255), nullable=True)#（可选）立绘/头像图片地址
    #一个妾室图鉴可以出现在多个“关系”中
    emperor_relations = db.relationship('EmperorConcubine', back_populates='concubine')

#3.皇帝与妾的关系表
class EmperorConcubine(db.Model):
    __tablename__ = 'emperor_concubines'
    id = db.Column(db.Integer, primary_key=True)

    #外键：关联皇帝id
    emperor_id = db.Column(db.Integer, db.ForeignKey('emperors.id'), nullable=False)
    #外键：关联妾id
    concubine_id = db.Column(db.Integer, db.ForeignKey('concubines.id'),nullable=False)
    #亲密度
    intimacy = db.Column(db.Integer, default=10)
    status = db.Column(db.Enum('unlocked','locked'), default='locked', nullable=False)
    last_interact_at = db.Column(db.DateTime, default=datetime.now(timezone.utc))
    #建立关系
    emperor = db.relationship('Emperor', back_populates='concubine_relations')
    concubine = db.relationship('Concubine', back_populates='emperor_relations')
    #建立联合唯一索引，确保一个皇帝不能重复拥有同一个妾室
    __table_args__ = (db.UniqueConstraint('emperor_id', 'concubine_id',name = '_emperor_concubine_uc'),)
