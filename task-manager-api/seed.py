"""Script para popular o banco com dados iniciais"""
import logging
import os
from datetime import timedelta

from sqlalchemy import delete

from app import create_app
from config import Settings
from constants import (ADMIN_ROLE, DEFAULT_ROLE, MANAGER_ROLE, STATUS_CANCELLED, STATUS_DONE, STATUS_IN_PROGRESS,
                       PRIORITY_CRITICAL, PRIORITY_HIGH, PRIORITY_LOW, PRIORITY_MEDIUM, STATUS_PENDING)
from database import commit_or_raise, db
from models.category import Category
from models.task import Task
from models.user import User
from utils.dates import utcnow

log = logging.getLogger('seed')

# Demo logins, used only outside production. Override each one through its environment variable.
DEV_PASSWORD_FALLBACKS = {
    'SEED_ADMIN_PASSWORD': '1234',
    'SEED_USER_PASSWORD': 'abcd',
    'SEED_MANAGER_PASSWORD': 'pass',
}

USERS = [
    ('João Silva', 'joao@email.com', 'SEED_ADMIN_PASSWORD', ADMIN_ROLE),
    ('Maria Santos', 'maria@email.com', 'SEED_USER_PASSWORD', DEFAULT_ROLE),
    ('Pedro Oliveira', 'pedro@email.com', 'SEED_MANAGER_PASSWORD', MANAGER_ROLE),
]

CATEGORIES = [
    ('Backend', 'Tarefas de backend', '#3498db'),
    ('Frontend', 'Tarefas de frontend', '#2ecc71'),
    ('DevOps', 'Tarefas de infraestrutura', '#e74c3c'),
    ('Bug', 'Correção de bugs', '#e67e22'),
]


def _tasks_data(users, categories):
    """Rows as (title, description, status, priority, user index, category index, extra fields)."""
    now = utcnow()
    rows = [
        ('Implementar autenticação JWT', 'Adicionar autenticação real com JWT', STATUS_PENDING, PRIORITY_CRITICAL, 0, 0,
         {'due_date': now - timedelta(days=3)}),
        ('Criar tela de login', 'Tela de login responsiva', STATUS_IN_PROGRESS, PRIORITY_HIGH, 1, 1,
         {'due_date': now + timedelta(days=5)}),
        ('Configurar CI/CD', 'Pipeline com GitHub Actions', STATUS_DONE, PRIORITY_HIGH, 2, 2, {'tags': 'devops,ci,github'}),
        ('Corrigir bug no filtro de busca', 'Filtro não funciona com caracteres especiais', STATUS_PENDING,
         PRIORITY_CRITICAL, 0, 3, {'due_date': now - timedelta(days=1)}),
        ('Adicionar paginação na API', 'Endpoints retornam todos os registros', STATUS_PENDING, PRIORITY_MEDIUM, 0, 0,
         {'due_date': now + timedelta(days=10)}),
        ('Escrever testes unitários', 'Cobertura mínima de 80%', STATUS_PENDING, PRIORITY_HIGH, 1, 0, {}),
        ('Documentar API com Swagger', 'Gerar documentação automática', STATUS_CANCELLED, PRIORITY_LOW, 2, 0, {}),
        ('Refatorar models', 'Melhorar organização dos models', STATUS_IN_PROGRESS, PRIORITY_MEDIUM, 1, 0,
         {'tags': 'refactor,tech-debt'}),
        ('Configurar monitoramento', 'Prometheus + Grafana', STATUS_PENDING, PRIORITY_LOW, 2, 2,
         {'due_date': now + timedelta(days=20)}),
        ('Melhorar validações de input', 'Usar marshmallow ou pydantic', STATUS_PENDING, PRIORITY_MEDIUM, 0, 0,
         {'tags': 'improvement,validation'}),
    ]
    return [Task(title=title, description=description, status=status, priority=priority,
                 user_id=users[user].id, category_id=categories[category].id, **extra)
            for title, description, status, priority, user, category, extra in rows]


def _create_user(settings, name, email, password_variable, role):
    password = os.environ.get(password_variable)
    if not password:
        if settings.is_production:
            raise SystemExit(f'{password_variable} é obrigatória quando APP_ENV=production; seed cancelado')
        password = DEV_PASSWORD_FALLBACKS[password_variable]
        log.warning('%s não definida: usando a senha de desenvolvimento para %s', password_variable, email)
    user = User(name=name, email=email, role=role)
    user.set_password(password)
    return user


def seed_data():
    settings = Settings()
    with create_app(settings).app_context():
        users = [_create_user(settings, *row) for row in USERS]  # fails before touching data when production lacks passwords
        # One transaction: a failure anywhere rolls back, leaving the previous data untouched.
        for model in (Task, User, Category):
            db.session.execute(delete(model))
        categories = [Category(name=name, description=description, color=color)
                      for name, description, color in CATEGORIES]
        db.session.add_all(users + categories)
        db.session.flush()  # assigns the ids the tasks reference
        db.session.add_all(_tasks_data(users, categories))
        commit_or_raise('Erro ao popular o banco')
        log.info("Seed concluído com sucesso!")
        log.info("  %s usuários", User.count())
        log.info("  %s categorias", Category.count())
        log.info("  %s tasks", Task.count())


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    seed_data()
