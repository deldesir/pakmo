"""Add CourseSection, Grading models, and update CourseEnrollment (FINAL - manual)

Revision ID: 90bfdf99519b
Revises: aa66d8798ebd
Create Date: 2025-07-06 14:20:00.123456 # Placeholder, use actual generated timestamp

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '90bfdf99519b' # Use the generated ID
down_revision = 'aa66d8798ebd'
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # 1. Create course_sections table (idempotent)
    if not inspector.has_table("course_sections"):
        op.create_table('course_sections',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('course_id', sa.Integer(), nullable=False),
            sa.Column('school_id', sa.Integer(), nullable=False),
            sa.Column('academic_period_id', sa.Integer(), nullable=False),
            sa.Column('section_identifier', sa.String(length=50), nullable=False),
            sa.Column('teacher_person_id', sa.Integer(), nullable=True),
            sa.Column('max_capacity', sa.Integer(), nullable=True),
            sa.Column('meeting_days', sa.String(length=100), nullable=True),
            sa.Column('start_time', sa.Time(), nullable=True),
            sa.Column('end_time', sa.Time(), nullable=True),
            sa.Column('location', sa.String(length=100), nullable=True),
            sa.Column('status', sa.String(length=50), nullable=False, server_default='active'),
            sa.Column('created_at', sa.DateTime(), nullable=True, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(), nullable=True, server_default=sa.func.now(), onupdate=sa.func.now()),
            sa.ForeignKeyConstraint(['academic_period_id'], ['academic_periods.id'], name='fk_course_sections_academic_period_id_academic_periods', ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['course_id'], ['courses_new.id'], name='fk_course_sections_course_id_courses_new', ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['school_id'], ['schools.id'], name='fk_course_sections_school_id_schools', ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['teacher_person_id'], ['persons.id'], name='fk_course_sections_teacher_person_id_persons'),
            sa.PrimaryKeyConstraint('id', name='pk_course_sections'),
            sa.UniqueConstraint('course_id', 'academic_period_id', 'section_identifier', name='uq_course_period_section_identifier'),
            sa.CheckConstraint("status IN ('active', 'pending_approval', 'full', 'cancelled', 'completed')", name='ck_section_status')
        )
        print("Created `course_sections` table.")
    else:
        print("`course_sections` table already exists.")

    # 2. Modify course_enrollments table
    with op.batch_alter_table('course_enrollments', schema=None) as batch_op:

        columns = [col['name'] for col in inspector.get_columns('course_enrollments')]
        if 'course_section_id' not in columns:
            batch_op.add_column(sa.Column('course_section_id', sa.Integer(), nullable=True))
            print("Added `course_section_id` column to `course_enrollments`.")
        else:
            print("`course_section_id` column already exists in `course_enrollments`.")

        current_constraints = inspector.get_unique_constraints('course_enrollments')
        old_constraint_name = 'uq_student_course_enrollment'

        if any(c['name'] == old_constraint_name for c in current_constraints):
            try:
                batch_op.drop_constraint(old_constraint_name, type_='unique')
                print(f"Dropped unique constraint '{old_constraint_name}'.")
            except Exception as e:
                print(f"Warning: Failed to drop unique constraint '{old_constraint_name}': {e}")
        else:
            print(f"Unique constraint '{old_constraint_name}' not found, assuming already dropped or name differs.")

        new_constraint_name = 'uq_student_section_enrollment'
        current_constraints = inspector.get_unique_constraints('course_enrollments') # Re-check after potential drop
        if not any(c['name'] == new_constraint_name for c in current_constraints):
            batch_op.create_unique_constraint(new_constraint_name, ['student_person_id', 'course_section_id'])
            print(f"Created unique constraint '{new_constraint_name}'.")
        else:
            print(f"Unique constraint '{new_constraint_name}' already exists.")

        fk_name = 'fk_course_enrollments_course_section_id_course_sections'
        current_fks = inspector.get_foreign_keys('course_enrollments')
        if not any(fk['name'] == fk_name for fk in current_fks):
            batch_op.create_foreign_key(fk_name, 'course_sections', ['course_section_id'], ['id'])
            print(f"Created foreign key '{fk_name}'.")
        else:
            print(f"Foreign key '{fk_name}' already exists.")

def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    with op.batch_alter_table('course_enrollments', schema=None) as batch_op:
        current_fks = inspector.get_foreign_keys('course_enrollments')
        fk_name = 'fk_course_enrollments_course_section_id_course_sections'
        if any(fk['name'] == fk_name for fk in current_fks):
            batch_op.drop_constraint(fk_name, type_='foreignkey')
            print(f"Downgrade: Dropped FK '{fk_name}'.")

        current_constraints = inspector.get_unique_constraints('course_enrollments')
        new_constraint_name = 'uq_student_section_enrollment'
        if any(c['name'] == new_constraint_name for c in current_constraints):
            batch_op.drop_constraint(new_constraint_name, type_='unique')
            print(f"Downgrade: Dropped UQ '{new_constraint_name}'.")

        original_constraint_name = 'uq_student_course_enrollment'
        current_constraints_after_drop = inspector.get_unique_constraints('course_enrollments')
        if not any(c['name'] == original_constraint_name for c in current_constraints_after_drop):
            batch_op.create_unique_constraint(original_constraint_name, ['student_person_id', 'course_id'])
            print(f"Downgrade: Recreated UQ '{original_constraint_name}'.")

        columns = [col['name'] for col in inspector.get_columns('course_enrollments')]
        if 'course_section_id' in columns:
            batch_op.drop_column('course_section_id')
            print("Downgrade: Dropped column 'course_section_id'.")

    if inspector.has_table("course_sections"):
        op.drop_table('course_sections')
        print("Downgrade: Dropped table 'course_sections'.")
    else:
        print("Downgrade: Table 'course_sections' not found for dropping.")
