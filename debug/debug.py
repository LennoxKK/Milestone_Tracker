# debug.py
from debug.controllers.base_controller import BaseController
from flask import render_template, request, flash, redirect, url_for, jsonify
from datetime import datetime, timedelta
from sqlalchemy import inspect, func, text
import json

class DebugController(BaseController):
    def __init__(self, app, db):
        super().__init__(app, db)
        self.register_routes()
    
    def register_routes(self):
        """Register all debug routes"""
        routes = [
            ('/debug/db', 'debug_database', self.debug_database, {}),
            ('/debug/query', 'debug_query', self.debug_query, {'methods': ['GET', 'POST']}),
            ('/debug/reset', 'debug_reset', self.debug_reset, {}),
            ('/debug/export', 'debug_export', self.debug_export, {}),
            ('/debug/stats', 'debug_stats', self.debug_stats, {}),
            ('/debug/schema', 'debug_schema', self.debug_schema, {}),
        ]
        
        for rule, endpoint, view_func, options in routes:
            self.register_route(rule, endpoint, view_func, **options)
    
    def debug_database(self):
        """Show database overview and all records"""
        try:
            from main.models import Milestone
            
            inspector = inspect(self.db.engine)
            tables = inspector.get_table_names()
            
            milestones = Milestone.query.order_by(Milestone.id.desc()).all()
            
            # Statistics
            total_count = Milestone.query.count()
            paper_count = Milestone.query.filter_by(category='paper').count()
            study_count = Milestone.query.filter_by(category='study').count()
            completed_count = Milestone.query.filter_by(completed=True).count()
            archived_count = Milestone.query.filter_by(archived=True).count()
            
            # Count by day
            days = {}
            for milestone in milestones:
                day = milestone.day_number
                days[day] = days.get(day, 0) + 1
            
            return render_template('debug/debug.html',
                                 milestones=milestones,
                                 tables=tables,
                                 total_count=total_count,
                                 paper_count=paper_count,
                                 study_count=study_count,
                                 completed_count=completed_count,
                                 archived_count=archived_count,
                                 days=days)
        
        except Exception as e:
            flash(f'Error loading debug view: {str(e)}', 'danger')
            return render_template('debug/debug.html',
                                 milestones=[],
                                 tables=[],
                                 total_count=0,
                                 paper_count=0,
                                 study_count=0,
                                 completed_count=0,
                                 archived_count=0,
                                 days={})
    
    def debug_query(self):
        """Execute raw SQL queries"""
        from main.models import Milestone
        
        results = None
        error = None
        query = ""
        
        if request.method == 'POST':
            query = request.form.get('sql_query', '').strip()
            
            if query:
                try:
                    # Execute the query
                    result = self.db.session.execute(text(query))
                    
                    # Try to fetch results
                    try:
                        rows = result.fetchall()
                        
                        # Get column names
                        if result.cursor.description:
                            columns = [desc[0] for desc in result.cursor.description]
                            results = {
                                'columns': columns,
                                'rows': rows,
                                'rowcount': result.rowcount
                            }
                        else:
                            results = {
                                'message': f'Query executed successfully. Rows affected: {result.rowcount}'
                            }
                            
                    except Exception as e:
                        # For queries that don't return results
                        self.db.session.commit()
                        results = {
                            'message': f'Query executed successfully. Rows affected: {result.rowcount}'
                        }
                        
                except Exception as e:
                    error = str(e)
                    self.db.session.rollback()
        
        return render_template('debug/debug_query.html',
                             results=results,
                             error=error,
                             query=query)
    
    def debug_reset(self):
        """Reset database (for testing only)"""
        from main.models import Milestone
        
        try:
            self.db.drop_all()
            self.db.create_all()
            
            # Reinitialize with default data
            today = datetime.now()
            
            # Paper milestones
            PAPER_MILESTONES = [
                {'day': 1, 'title': 'Abstract & Introduction', 'description': 'Extract and reorganize core content'},
                {'day': 1, 'title': 'Literature Review Outline', 'description': 'Gather theoretical sections and organize'},
                {'day': 2, 'title': 'Methodology Section', 'description': 'Reframe 5C Model application as Methodology'},
                {'day': 2, 'title': 'Case Study Details', 'description': 'Prepare case study for Methodology section'},
                {'day': 3, 'title': 'Discussion Section', 'description': 'Extract and reorganize discussion content'},
                {'day': 3, 'title': 'Conclusion & Acknowledgements', 'description': 'Finalize conclusion and add acknowledgments'}
            ]
            
            # Study milestones
            STUDY_MILESTONES = {
                'math': {'title': 'Engineering Mathematics', 'target': '23 pages per day', 'goal': 'Build strong problem-solving + theory foundation'},
                'signals': {'title': 'Signal Analysis', 'target': '20 pages per day', 'goal': 'Master transforms, systems, and signals intuition'},
                'digital': {'title': 'Digital Electronics', 'target': '2 slides per day', 'goal': 'Logic design, timing, and architecture consistency'},
                'analog': {'title': 'Analog Electronics', 'target': '1 slide per day', 'goal': 'Deep understanding, not speed (analog needs patience)'},
                'software': {'title': 'Software Engineering', 'target': '1 slide per day', 'goal': 'Design principles, architecture, and clean thinking'}
            }
            
            # Add paper milestones
            for paper_milestone in PAPER_MILESTONES:
                deadline = today + timedelta(days=paper_milestone['day']-1)
                milestone = Milestone(
                    title=paper_milestone['title'],
                    description=paper_milestone['description'],
                    category='paper',
                    subject='paper_restructuring',
                    target='Complete section',
                    deadline=deadline,
                    day_number=paper_milestone['day']
                )
                self.db.session.add(milestone)
            
            # Add study milestones for next 7 days
            for day in range(1, 8):
                deadline = today + timedelta(days=day-1)
                for subject_key, details in STUDY_MILESTONES.items():
                    milestone = Milestone(
                        title=details['title'],
                        description=details['goal'],
                        category='study',
                        subject=subject_key,
                        target=details['target'],
                        deadline=deadline,
                        day_number=day,
                        specific_goals=json.dumps({
                            'topics': '',
                            'notes': '',
                            'resources': ''
                        })
                    )
                    self.db.session.add(milestone)
            
            self.db.session.commit()
            
            flash('Database reset successfully!', 'success')
            return redirect(url_for('debug_database'))
        
        except Exception as e:
            flash(f'Error resetting database: {str(e)}', 'danger')
            return redirect(url_for('debug_database'))
    
    def debug_export(self):
        """Export database as JSON"""
        from main.models import Milestone
        
        milestones = Milestone.query.all()
        
        # Convert to list of dictionaries
        data = []
        for milestone in milestones:
            data.append({
                'id': milestone.id,
                'title': milestone.title,
                'description': milestone.description,
                'category': milestone.category,
                'subject': milestone.subject,
                'target': milestone.target,
                'deadline': milestone.deadline.isoformat() if milestone.deadline else None,
                'completed': milestone.completed,
                'archived': milestone.archived,
                'completed_date': milestone.completed_date.isoformat() if milestone.completed_date else None,
                'archived_date': milestone.archived_date.isoformat() if milestone.archived_date else None,
                'day_number': milestone.day_number,
                'specific_goals': milestone.specific_goals,
                'created_at': milestone.created_at.isoformat() if milestone.created_at else None,
            })
        
        return jsonify({
            'milestones': data,
            'count': len(data),
            'exported_at': datetime.utcnow().isoformat(),
            'schema_version': '1.0'
        })
    
    def debug_stats(self):
        """Get detailed statistics about the database"""
        from main.models import Milestone
        
        stats = {}
        
        try:
            # Basic counts
            stats['total_milestones'] = Milestone.query.count()
            stats['completed'] = Milestone.query.filter_by(completed=True).count()
            stats['archived'] = Milestone.query.filter_by(archived=True).count()
            
            # Count by category
            stats['by_category'] = {
                'paper': Milestone.query.filter_by(category='paper').count(),
                'study': Milestone.query.filter_by(category='study').count()
            }
            
            # Count by subject
            subjects = ['math', 'signals', 'digital', 'analog', 'software']
            stats['by_subject'] = {}
            for subject in subjects:
                stats['by_subject'][subject] = Milestone.query.filter_by(subject=subject).count()
            
            # Completion rate
            if stats['total_milestones'] > 0:
                stats['completion_rate'] = round((stats['completed'] / stats['total_milestones']) * 100, 1)
            else:
                stats['completion_rate'] = 0
            
            # Days with most milestones
            day_counts = self.db.session.query(
                Milestone.day_number,
                func.count(Milestone.id).label('count')
            ).group_by(Milestone.day_number).order_by(func.count(Milestone.id).desc()).all()
            
            stats['busiest_days'] = [{'day': day, 'count': count} for day, count in day_counts[:5]]
            
            # Recent activity
            recent = Milestone.query.order_by(Milestone.created_at.desc()).limit(5).all()
            stats['recent_activity'] = []
            for m in recent:
                stats['recent_activity'].append({
                    'id': m.id,
                    'title': m.title,
                    'created_at': m.created_at.isoformat() if m.created_at else None,
                    'category': m.category
                })
            
            # Database info
            stats['database_info'] = {
                'tables': inspect(self.db.engine).get_table_names(),
                'timestamp': datetime.utcnow().isoformat()
            }
            
            return jsonify(stats)
        
        except Exception as e:
            return jsonify({
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }), 500
    
    def debug_schema(self):
        """Show database schema"""
        from main.models import Milestone
        
        schema = {
            'Milestone': {
                'table_name': 'milestone',
                'columns': []
            }
        }
        
        # Get column info using SQLAlchemy inspection
        inspector = inspect(self.db.engine)
        columns = inspector.get_columns('milestone')
        
        for column in columns:
            schema['Milestone']['columns'].append({
                'name': column['name'],
                'type': str(column['type']),
                'nullable': column.get('nullable', True),
                'default': column.get('default'),
                'primary_key': column.get('primary_key', False)
            })
        
        return jsonify(schema)