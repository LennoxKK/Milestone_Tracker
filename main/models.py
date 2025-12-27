from datetime import datetime, timedelta,time
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Category(db.Model):
    __tablename__ = 'category'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    label = db.Column(db.String(100), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationship
    milestones = db.relationship('Milestone', back_populates='category_obj', lazy=True)
    
    def __repr__(self):
        return f'<Category {self.name}>'


class Subject(db.Model):
    __tablename__ = 'subject'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    label = db.Column(db.String(100), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    category_obj = db.relationship('Category', backref='subjects', lazy=True)
    milestones = db.relationship('Milestone', back_populates='subject_obj', lazy=True)
    
    def __repr__(self):
        return f'<Subject {self.name}>'


class Milestone(db.Model):
    __tablename__ = 'milestone'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    
    # Foreign Keys
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=True)
    
    target = db.Column(db.String(100), nullable=True)
    deadline = db.Column(db.DateTime, nullable=False)
    completed = db.Column(db.Boolean, default=False)
    archived = db.Column(db.Boolean, default=False)
    completed_date = db.Column(db.DateTime, nullable=True)
    archived_date = db.Column(db.DateTime, nullable=True)
    day_number = db.Column(db.Integer, nullable=True)
    specific_goals = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    day_id = db.Column(db.Integer, db.ForeignKey('day.id'), nullable=True)
    
    # Relationships
    category_obj = db.relationship('Category', back_populates='milestones', lazy=True)
    subject_obj = db.relationship('Subject', back_populates='milestones', lazy=True)
    day = db.relationship('Day', backref='milestones', lazy=True)
    
    def __repr__(self):
        return f'<Milestone {self.title}>'
    
    # Properties for backward compatibility
    @property
    def category(self):
        return self.category_obj.name if self.category_obj else None
    
    @category.setter
    def category(self, value):
        if isinstance(value, int):
            self.category_id = value
        else:
            # Find category by name
            cat = Category.query.filter_by(name=value).first()
            if cat:
                self.category_id = cat.id
    
    @property
    def subject(self):
        return self.subject_obj.name if self.subject_obj else None
    
    @subject.setter
    def subject(self, value):
        if isinstance(value, int):
            self.subject_id = value
        elif value:
            # Find subject by name
            subj = Subject.query.filter_by(name=value).first()
            if subj:
                self.subject_id = subj.id
        else:
            self.subject_id = None
    
    # All existing methods remain the same...
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'category': self.category,
            'subject': self.subject,
            'target': self.target,
            'deadline': self.deadline.strftime('%Y-%m-%d %H:%M') if self.deadline else None,
            'completed': self.completed,
            'archived': self.archived,
            'completed_date': self.completed_date.strftime('%Y-%m-%d %H:%M') if self.completed_date else None,
            'archived_date': self.archived_date.strftime('%Y-%m-%d %H:%M') if self.archived_date else None,
            'day_number': self.day_number,
            'specific_goals': self.specific_goals,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else None,
            'day_id': self.day_id,
        }


    def is_late(self):
        if not self.deadline or self.completed:
            return False

        # If deadline has a specific time → never late
        if self.deadline.time() != time(0, 0):
            return False

        # Date-only deadline → late only if the day has passed
        now = datetime.utcnow().date()
        deadline_date = self.deadline.date()

        return now > deadline_date

    
    def get_status(self):
        if self.completed:
            return 'complete'
        if self.is_late():
            return 'late'
        return 'pending'
    
    def archive(self):
        self.archived = True
        self.archived_date = datetime.utcnow()
    
    def unarchive(self):
        self.archived = False
        self.archived_date = None
    
    def should_be_archived(self):
        if not self.completed or self.archived or not self.deadline:
            return False
        return self.deadline <= datetime.utcnow()
    
    def days_until_deadline(self):
        if not self.deadline:
            return None
        delta = self.deadline - datetime.utcnow()
        return delta.days
    
    def deadline_status(self):
        days = self.days_until_deadline()
        if days is None:
            return "No deadline"
        if days < 0:
            return f"Overdue by {abs(days)} day{'s' if abs(days) != 1 else ''}"
        if days == 0:
            return "Due today"
        if days == 1:
            return "Due tomorrow"
        return f"Due in {days} days"


class Day(db.Model):
    __tablename__ = 'day'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.DateTime, nullable=False)
    day_number = db.Column(db.Integer, nullable=False, unique=True)
    title = db.Column(db.String(200), nullable=True)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'Day {self.day_number} - {self.date.strftime("%Y-%m-%d")}'
    
    def to_dict(self):
        return {
            'id': self.id,
            'date': self.date.strftime('%Y-%m-%d') if self.date else None,
            'day_number': self.day_number,
            'title': self.title,
            'description': self.description,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else None,
            'milestone_count': len(self.milestones),
            'status': self.get_status(),
            'milestones': [m.to_dict() for m in self.milestones],
        }
    
    def get_status(self):
        if not self.milestones:
            return 'pending'
        if any(m.is_late() for m in self.milestones):
            return 'late'
        completed = sum(1 for m in self.milestones if m.completed)
        total = len(self.milestones)
        if completed == 0:
            return 'pending'
        if completed == total:
            return 'complete'
        return 'inprogress'
    
    def add_milestone(self, title, category, deadline, **kwargs):
        milestone = Milestone(title=title, category_id=category.id, deadline=deadline, day_id=self.id, **kwargs)
        db.session.add(milestone)
        return milestone
    
    def get_completed_milestones(self):
        return [m for m in self.milestones if m.completed]
    
    def get_pending_milestones(self):
        return [m for m in self.milestones if not m.completed]
    
    def get_late_milestones(self):
        return [m for m in self.milestones if m.is_late()]