
import click
from app import create_app, db
from flask_migrate import Migrate

app = create_app()
migrate = Migrate(app, db)

# Import models to register them with SQLAlchemy
from app.models import Category, SystemConfig, User

@app.cli.command()
def init_db():
    """Initialize database"""
    db.create_all()
    print("Database initialized!")

@app.cli.command()
def seed_db():
    """Seed database with initial data"""
    # Add default system configs
    configs = [
        {'config_key': 'site_name', 'config_value': '音乐推荐系统', 'description': '系统名称'},
        {'config_key': 'site_logo', 'config_value': '/static/user/logo.svg', 'description': '系统Logo'},
        {'config_key': 'per_page', 'config_value': '20', 'description': '每页显示数量'},
    ]

    for config in configs:
        if not SystemConfig.query.filter_by(config_key=config['config_key']).first():
            sc = SystemConfig(**config)
            db.session.add(sc)

    # Add default categories
    categories = [
        {'name': '流行', 'description': '流行音乐'},
        {'name': '摇滚', 'description': '摇滚音乐'},
        {'name': '爵士', 'description': '爵士音乐'},
        {'name': '古典', 'description': '古典音乐'},
    ]

    for i, cat in enumerate(categories):
        if not Category.query.filter_by(name=cat['name']).first():
            category = Category(
                name=cat['name'],
                description=cat['description'],
                sort_order=i
            )
            db.session.add(category)

    db.session.commit()
    print("Database seeded!")


@app.cli.command()
@click.argument('username')
@click.argument('email')
@click.password_option()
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


if __name__ == '__main__':
    app.run(host=app.config['HOST'], port=app.config['PORT'])
