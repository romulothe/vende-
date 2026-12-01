import os
import secrets
from pathlib import Path
from uuid import uuid4
from functools import wraps
from io import BytesIO
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for, send_from_directory
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import check_password_hash, generate_password_hash
from PIL import Image, ImageOps, UnidentifiedImageError
from models import Base, Product
from validation import validate_product


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY') or secrets.token_hex(32),
                      DATABASE_URL=os.environ.get('DATABASE_URL', 'sqlite:///' + str(Path(app.instance_path) / 'loja.db')),
                      ADMIN_PASSWORD_HASH=os.environ.get('ADMIN_PASSWORD_HASH', ''),
                      UPLOAD_FOLDER=Path(app.instance_path) / 'uploads', MAX_CONTENT_LENGTH=6 * 1024 * 1024,
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
                      SESSION_COOKIE_SECURE=os.environ.get('COOKIE_SECURE') == '1')
    if config:
        app.config.update(config)
    Path(app.instance_path).mkdir(exist_ok=True)
    uploads = Path(app.config['UPLOAD_FOLDER'])
    uploads.mkdir(parents=True, exist_ok=True)
    engine = create_engine(app.config['DATABASE_URL'])
    DB = sessionmaker(engine, expire_on_commit=False)
    app.extensions['db_session'] = DB

    @app.cli.command('init-db')
    def init_db():
        Base.metadata.create_all(engine)
        print('Banco inicializado.')

    @app.cli.command('seed')
    def seed():
        Base.metadata.create_all(engine)
        with DB.begin() as db:
            if db.scalar(select(func.count(Product.id))):
                print('Banco já contém produtos; nenhum dado alterado.')
                return
            for name, price, image in [('Televisor', '799.90', 'demo/tv.webp'), ('Produto demonstrativo', '149.90', 'demo/img1.webp')]:
                db.add(Product(name=name, price=price, stock=10, category='Demonstração', image=image))
        print('Produtos de demonstração cadastrados.')

    @app.route('/')
    def index():
        return render_template('index.html')

    return app


app = create_app()