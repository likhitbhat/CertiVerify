"""add_verifier_approval_and_issuer_scoping

Revision ID: 2769be04f979
Revises: bde521ef58a3
Create Date: 2026-12-11 22:24:32.521073

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '2769be04f979'
down_revision: Union[str, None] = 'bde521ef58a3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('trusted_certificates', schema=None) as batch_op:
        batch_op.add_column(sa.Column('issued_by_user_id', sa.Integer(), nullable=True))
        batch_op.create_index(batch_op.f('ix_trusted_certificates_issued_by_user_id'), ['issued_by_user_id'], unique=False)
        batch_op.create_foreign_key(
            'fk_trusted_certificates_issued_by_user_id',
            'users',
            ['issued_by_user_id'],
            ['id'],
            ondelete='SET NULL',
        )

    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column('institution_id', sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column(
                'approval_status',
                sa.String(length=20),
                server_default='APPROVED',
                nullable=False,
            )
        )
        batch_op.add_column(sa.Column('designation', sa.String(length=150), nullable=True))
        batch_op.add_column(sa.Column('verification_notes', sa.String(length=500), nullable=True))
        batch_op.create_index(batch_op.f('ix_users_institution_id'), ['institution_id'], unique=False)
        batch_op.create_foreign_key(
            'fk_users_institution_id',
            'institutions',
            ['institution_id'],
            ['id'],
            ondelete='SET NULL',
        )


def downgrade() -> None:
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_constraint('fk_users_institution_id', type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_users_institution_id'))
        batch_op.drop_column('verification_notes')
        batch_op.drop_column('designation')
        batch_op.drop_column('approval_status')
        batch_op.drop_column('institution_id')

    with op.batch_alter_table('trusted_certificates', schema=None) as batch_op:
        batch_op.drop_constraint('fk_trusted_certificates_issued_by_user_id', type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_trusted_certificates_issued_by_user_id'))
        batch_op.drop_column('issued_by_user_id')
