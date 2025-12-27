from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
import json
from main.models import db, Milestone, Day, Category, Subject

milestone_bp = Blueprint('milestone', __name__, url_prefix='')

class MilestoneController:
    @staticmethod
    def initialize_database():
        """Initialize database with days, categories, and subjects"""
        db.create_all()
        
        # Initialize categories if empty
        if Category.query.count() == 0:
            categories = [
                {'name': 'paper', 'label': 'Paper Restructuring'},
                {'name': 'study', 'label': 'Study Goal'},
            ]
            for cat in categories:
                db.session.add(Category(name=cat['name'], label=cat['label']))
            db.session.commit()
        
        # Initialize subjects if empty
        if Subject.query.count() == 0:
            subjects = [
                {'name': 'math', 'label': 'Engineering Mathematics', 'category_name': 'study'},
                {'name': 'signals', 'label': 'Signal Analysis', 'category_name': 'study'},
                {'name': 'digital', 'label': 'Digital Electronics', 'category_name': 'study'},
                {'name': 'analog', 'label': 'Analog Electronics', 'category_name': 'study'},
                {'name': 'software', 'label': 'Software Engineering', 'category_name': 'study'},
            ]
            for subj in subjects:
                category = Category.query.filter_by(name=subj['category_name']).first()
                if category:
                    db.session.add(Subject(name=subj['name'], label=subj['label'], category_id=category.id))
            db.session.commit()
        
        # Initialize days if empty
        if Day.query.count() == 0:
            # Create days for the next 7 days
            for day_num in range(1, 8):
                day_date = datetime.utcnow().date() + timedelta(days=day_num-1)
                day_datetime = datetime.combine(day_date, datetime.min.time())
                day = Day(
                    date=day_datetime,
                    day_number=day_num,
                    title=f'Day {day_num}',
                    description=f'Milestones for day {day_num}'
                )
                db.session.add(day)
            db.session.commit()
    
    @staticmethod
    def get_active_categories():
        """Get all active categories from database"""
        return Category.query.filter_by(is_active=True).order_by(Category.label).all()
    
    @staticmethod
    def get_active_subjects(category_id=None):
        """Get active subjects, optionally filtered by category"""
        query = Subject.query.filter_by(is_active=True)
        if category_id:
            query = query.filter_by(category_id=category_id)
        return query.order_by(Subject.label).all()

# ==================== ROUTE DEFINITIONS ====================

@milestone_bp.before_app_request
def initialize_database():
    """Initialize database before any request"""
    MilestoneController.initialize_database()

@milestone_bp.route('/')
def index():
    """Show all days with their status and summary"""
    try:
        days_query = Day.query.order_by(Day.day_number).all()
        day_summaries = []
        
        for day in days_query:
            day_milestones = [m for m in day.milestones if not m.archived]
            
            if not day_milestones:
                continue
                
            total_milestones = len(day_milestones)
            completed_milestones = sum(1 for m in day_milestones if m.completed)
            late_milestones = sum(1 for m in day_milestones if m.is_late())
            
            progress = round((completed_milestones / total_milestones) * 100, 1) if total_milestones > 0 else 0
            
            if late_milestones > 0:
                day_status = 'late'
            elif completed_milestones == total_milestones:
                day_status = 'complete'
            elif completed_milestones > 0:
                day_status = 'inprogress'
            else:
                day_status = 'pending'
            
            closest_deadline = None
            if day_milestones:
                active_milestones = [m for m in day_milestones if not m.completed]
                if active_milestones:
                    closest_milestone = min(
                        (m for m in active_milestones if m.deadline),
                        key=lambda m: m.deadline,
                        default=None
                    )
                    closest_deadline = closest_milestone.deadline if closest_milestone else None
                elif day_milestones:
                    closest_deadline = max(
                        (m.deadline for m in day_milestones if m.deadline),
                        default=None
                    )
            
            paper_count = sum(1 for m in day_milestones if m.category_obj and m.category_obj.name == 'paper')
            study_count = sum(1 for m in day_milestones if m.category_obj and m.category_obj.name == 'study')
            
            day_summaries.append({
                'day_number': day.day_number,
                'date': day.date,
                'status': day_status,
                'progress': progress,
                'total_milestones': total_milestones,
                'completed_milestones': completed_milestones,
                'late_milestones': late_milestones,
                'paper_count': paper_count,
                'study_count': study_count,
                'closest_deadline': closest_deadline
            })
        
        all_milestones = Milestone.query.filter_by(archived=False).all()
        total_milestones = len(all_milestones)
        completed_milestones = sum(1 for m in all_milestones if m.completed)
        progress = round((completed_milestones / total_milestones) * 100, 1) if total_milestones > 0 else 0
        archived_count = Milestone.query.filter_by(archived=True).count()
        
        return render_template('index.html',
                             day_summaries=day_summaries,
                             progress=progress,
                             completed=completed_milestones,
                             total=total_milestones,
                             archived_count=archived_count)
    
    except Exception as e:
        flash(f'Error loading milestones: {str(e)}', 'danger')
        return render_template('index.html',
                             day_summaries=[],
                             progress=0.0,
                             completed=0,
                             total=0,
                             archived_count=0)

@milestone_bp.route('/day/<int:day_number>')
def day_view(day_number):
    """View milestones for a specific day"""
    day = Day.query.filter_by(day_number=day_number).first_or_404()
    milestones = Milestone.query.filter_by(day_id=day.id, archived=False).all()
    return render_template('day_view.html', day=day, milestones=milestones, day_status=day.get_status())

@milestone_bp.route('/add', methods=['GET', 'POST'])
def add_milestone():
    """Add a new milestone"""
    if request.method == 'POST':
        title = request.form['title']
        description = request.form.get('description', '')
        category_id = int(request.form['category'])
        subject_id = request.form.get('subject')
        if subject_id:
            subject_id = int(subject_id)
        target = request.form.get('target', '')
        day_number = int(request.form['day_number'])
        
        day = Day.query.filter_by(day_number=day_number).first()
        if not day:
            flash(f'Day {day_number} not found!', 'danger')
            return redirect(url_for('milestone.add_milestone'))
        
        specific_goals = request.form.get('goals_json') or None
        
        # Get deadline from form or default to day.date
        deadline_str = request.form.get('deadline')
        if deadline_str:
            try:
                deadline = datetime.strptime(deadline_str, '%Y-%m-%d')
                # Ensure deadline is a datetime with time component
                if deadline.time() == datetime.min.time():
                    deadline = deadline
                else:
                    deadline = datetime.combine(deadline.date(), datetime.min.time())
            except ValueError:
                deadline = day.date
                flash('Invalid deadline format. Using day date as default.', 'warning')
        else:
            deadline = day.date
        
        milestone = Milestone(
            title=title,
            description=description,
            category_id=category_id,
            subject_id=subject_id,
            target=target,
            deadline=deadline,
            day_id=day.id,
            day_number=day_number,
            specific_goals=specific_goals
        )
        
        db.session.add(milestone)
        db.session.commit()
        flash('Milestone added successfully!', 'success')
        return redirect(url_for('milestone.index'))
    
    days = Day.query.order_by(Day.day_number).all()
    categories = MilestoneController.get_active_categories()
    subjects = MilestoneController.get_active_subjects()
    
    # Calculate default deadline (tomorrow as example)
    default_deadline = (datetime.utcnow() + timedelta(days=1)).strftime('%Y-%m-%d')
    
    return render_template('add_milestone.html', 
                         days=days, 
                         categories=categories, 
                         subjects=subjects,
                         default_deadline=default_deadline)

@milestone_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_milestone(id):
    """Edit an existing milestone"""
    milestone = Milestone.query.get_or_404(id)
    
    if request.method == 'POST':
        milestone.title = request.form['title']
        milestone.description = request.form.get('description', '')
        milestone.category_id = int(request.form['category'])
        
        subject_id = request.form.get('subject')
        milestone.subject_id = int(subject_id) if subject_id else None
        
        milestone.target = request.form.get('target', '')
        
        # Handle day number change
        new_day_number = int(request.form['day_number'])
        if milestone.day_number != new_day_number:
            milestone.day_number = new_day_number
            day = Day.query.filter_by(day_number=new_day_number).first()
            if day:
                milestone.day_id = day.id
        
        # Handle deadline separately
        deadline_str = request.form.get('deadline')
        if deadline_str:
            try:
                new_deadline = datetime.strptime(deadline_str, '%Y-%m-%d')
                # Ensure deadline is a datetime with time component
                if new_deadline.time() == datetime.min.time():
                    milestone.deadline = new_deadline
                else:
                    milestone.deadline = datetime.combine(new_deadline.date(), datetime.min.time())
            except ValueError:
                flash('Invalid deadline format. Deadline not changed.', 'warning')
        
        if request.form.get('goals_json'):
            milestone.specific_goals = request.form['goals_json']
        
        db.session.commit()
        flash('Milestone updated successfully!', 'success')
        return redirect(url_for('milestone.index'))
    
    days = Day.query.order_by(Day.day_number).all()
    categories = MilestoneController.get_active_categories()
    subjects = MilestoneController.get_active_subjects()
    
    return render_template('edit_milestone.html', 
                         milestone=milestone, 
                         days=days,
                         categories=categories,
                         subjects=subjects)

@milestone_bp.route('/complete/<int:id>')
def complete_milestone(id):
    """Toggle milestone completion status"""
    milestone = Milestone.query.get_or_404(id)
    milestone.completed = not milestone.completed
    milestone.completed_date = datetime.utcnow() if milestone.completed else None
    
    if milestone.completed:
        now = datetime.utcnow()
        if milestone.deadline and milestone.deadline <= now:
            milestone.archive()
            flash('Milestone completed and archived (deadline passed)!', 'success')
        else:
            flash('Milestone marked as complete!', 'success')
    else:
        if milestone.archived:
            milestone.unarchive()
        flash('Milestone marked as incomplete!', 'warning')
    
    db.session.commit()
    return redirect(request.referrer or url_for('milestone.index'))

@milestone_bp.route('/archive/<int:id>')
def archive_milestone(id):
    """Manually archive a milestone"""
    milestone = Milestone.query.get_or_404(id)
    if not milestone.completed:
        flash('Only completed milestones can be archived!', 'warning')
    else:
        milestone.archive()
        db.session.commit()
        flash('Milestone archived!', 'success')
    return redirect(request.referrer or url_for('milestone.index'))

@milestone_bp.route('/unarchive/<int:id>')
def unarchive_milestone(id):
    """Unarchive a milestone"""
    milestone = Milestone.query.get_or_404(id)
    milestone.unarchive()
    db.session.commit()
    flash('Milestone unarchived!', 'success')
    return redirect(request.referrer or url_for('milestone.archive_view'))

@milestone_bp.route('/delete/<int:id>')
def delete_milestone(id):
    """Delete a milestone"""
    milestone = Milestone.query.get_or_404(id)
    db.session.delete(milestone)
    db.session.commit()
    flash('Milestone deleted successfully!', 'success')
    return redirect(request.referrer or url_for('milestone.index'))

@milestone_bp.route('/archive_view')
def archive_view():
    """View all archived milestones"""
    archived = Milestone.query.filter_by(archived=True).order_by(Milestone.archived_date.desc()).all()
    return render_template('archive.html', archived=archived)

@milestone_bp.route('/api/update_goals/<int:id>', methods=['POST'])
def update_goals(id):
    """API endpoint to update specific goals"""
    milestone = Milestone.query.get_or_404(id)
    data = request.json
    
    if milestone.specific_goals:
        current_goals = json.loads(milestone.specific_goals)
    else:
        current_goals = {}
    
    current_goals.update(data)
    milestone.specific_goals = json.dumps(current_goals)
    
    db.session.commit()
    return jsonify({'success': True, 'goals': current_goals})

@milestone_bp.route('/api/get_goals/<int:id>')
def get_goals(id):
    """API endpoint to get specific goals"""
    milestone = Milestone.query.get_or_404(id)
    
    if milestone.specific_goals:
        goals = json.loads(milestone.specific_goals)
    else:
        goals = {}
    
    return jsonify(goals)

# Category management routes
@milestone_bp.route('/categories')
def manage_categories():
    """Manage categories"""
    categories = Category.query.all()
    return render_template('milestone/manage_categories.html', categories=categories)

@milestone_bp.route('/categories/add', methods=['POST'])
def add_category():
    """Add new category"""
    name = request.form['name'].strip().lower().replace(' ', '_')
    label = request.form['label'].strip()
    
    if Category.query.filter_by(name=name).first():
        flash('Category already exists!', 'warning')
    else:
        cat = Category(name=name, label=label)
        db.session.add(cat)
        db.session.commit()
        flash('Category added successfully!', 'success')
    
    return redirect(url_for('milestone.manage_categories'))

@milestone_bp.route('/categories/toggle/<int:id>')
def toggle_category(id):
    """Toggle category active status"""
    category = Category.query.get_or_404(id)
    category.is_active = not category.is_active
    db.session.commit()
    flash(f'Category {"activated" if category.is_active else "deactivated"}!', 'success')
    return redirect(url_for('milestone.manage_categories'))

# Subject management routes
@milestone_bp.route('/subjects')
def manage_subjects():
    """Manage subjects"""
    subjects = Subject.query.all()
    categories = Category.query.filter_by(is_active=True).all()
    return render_template('milestone/manage_subjects.html', subjects=subjects, categories=categories)

@milestone_bp.route('/subjects/add', methods=['POST'])
def add_subject():
    """Add new subject"""
    name = request.form['name'].strip().lower().replace(' ', '_')
    label = request.form['label'].strip()
    category_id = int(request.form['category'])
    
    if Subject.query.filter_by(name=name).first():
        flash('Subject already exists!', 'warning')
    else:
        subj = Subject(name=name, label=label, category_id=category_id)
        db.session.add(subj)
        db.session.commit()
        flash('Subject added successfully!', 'success')
    
    return redirect(url_for('milestone.manage_subjects'))

@milestone_bp.route('/subjects/toggle/<int:id>')
def toggle_subject(id):
    """Toggle subject active status"""
    subject = Subject.query.get_or_404(id)
    subject.is_active = not subject.is_active
    db.session.commit()
    flash(f'Subject {"activated" if subject.is_active else "deactivated"}!', 'success')
    return redirect(url_for('milestone.manage_subjects'))