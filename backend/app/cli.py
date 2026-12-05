"""Setup and background-processing commands."""
from time import sleep

import click
from flask import current_app
from flask.cli import with_appcontext

from app import db
from app.models import Category, SystemConfig, User
from app.services.demo import seed_demo_tracks


@click.command()
@with_appcontext
def init_db():
    """Create tables in the configured catalog database."""
    db.create_all()
    click.echo('Database initialized.')


@click.command()
@with_appcontext
def seed_db():
    """Add the default categories and system settings."""
    settings = {
        'site_name': ('音乐推荐系统', '系统名称'),
        'site_logo': ('/static/user/logo.svg', '系统Logo'),
        'per_page': ('20', '每页显示数量'),
    }
    for key, (value, description) in settings.items():
        if SystemConfig.query.filter_by(config_key=key).first() is None:
            db.session.add(SystemConfig(config_key=key, config_value=value, description=description))

    for index, name in enumerate(('流行', '摇滚', '爵士', '古典')):
        if Category.query.filter_by(name=name).first() is None:
            db.session.add(Category(name=name, description=f'{name}音乐', sort_order=index))
    db.session.commit()
    click.echo('Default settings and categories are ready.')


@click.command()
@with_appcontext
def seed_demo():
    """Generate and add synthetic audio examples for a local demo."""
    seed_demo_tracks(current_app.config['UPLOAD_FOLDER'])
    click.echo('Demo tracks are ready.')


@click.command()
@click.argument('username')
@click.argument('email')
@click.password_option()
@with_appcontext
def create_admin(username, email, password):
    """Create an administrator with a password entered at the prompt."""
    if len(password) < 8:
        raise click.ClickException('Password must contain at least 8 characters.')
    if User.query.filter((User.username == username) | (User.email == email)).first():
        raise click.ClickException('Username or email already exists.')
    admin = User(username=username, email=email, nickname='管理员', role='admin')
    admin.set_password(password)
    db.session.add(admin)
    db.session.commit()
    click.echo('Administrator created.')


@click.command()
@click.option('--once', is_flag=True, help='Process at most one queued job and exit.')
@with_appcontext
def separation_worker(once):
    """Run MDX23 jobs outside the web process."""
    queue = current_app.extensions['separation_queue']
    if not once:
        click.echo(f'Waiting for separation jobs in {queue.root}')
    while True:
        queue.cleanup()
        processed = queue.run_next()
        if once:
            return
        if not processed:
            sleep(2)


def register_commands(app):
    for command in (init_db, seed_db, seed_demo, create_admin, separation_worker):
        app.cli.add_command(command)
