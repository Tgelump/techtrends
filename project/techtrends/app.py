import logging
import sqlite3
import sys
from threading import Lock

from flask import Flask, jsonify, redirect, render_template, request, url_for, flash


# Configure logging to STDOUT and capture all Python logs at DEBUG level.
logging.basicConfig(
    level=logging.DEBUG,
    stream=sys.stdout,
    format='%(levelname)s:%(name)s:%(asctime)s, %(message)s',
    datefmt='%m/%d/%Y, %H:%M:%S',
    force=True,
)

logger = logging.getLogger(__name__)


# Database connection counter.
db_connection_count = 0
_db_counter_lock = Lock()


# Define the Flask application.
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your secret key'


def increment_db_connection_count():
    """Increase the global database connection counter in a thread-safe way."""
    global db_connection_count
    with _db_counter_lock:
        db_connection_count += 1


def get_db_connection_count():
    """Return the total number of successful database connections."""
    with _db_counter_lock:
        return db_connection_count


# Function to get a database connection.
# This function connects to database with the name `database.db`.
def get_db_connection():
    connection = sqlite3.connect('database.db')
    connection.row_factory = sqlite3.Row
    increment_db_connection_count()
    return connection


# Function to get a post using its ID.
def get_post(post_id):
    connection = get_db_connection()
    post = connection.execute(
        'SELECT * FROM posts WHERE id = ?',
        (post_id,),
    ).fetchone()
    connection.close()
    return post


# Define the main route of the web application.
@app.route('/')
def index():
    connection = get_db_connection()
    posts = connection.execute('SELECT * FROM posts').fetchall()
    connection.close()
    return render_template('index.html', posts=posts)


# Define how each individual article is rendered.
# If the post ID is not found a 404 page is shown.
@app.route('/<int:post_id>')
def post(post_id):
    post = get_post(post_id)
    if post is None:
        logger.info('Article with id "%s" not found. 404 page returned!', post_id)
        return render_template('404.html'), 404

    logger.info('Article "%s" retrieved!', post['title'])
    return render_template('post.html', post=post)


# Define the About Us page.
@app.route('/about')
def about():
    logger.info('About Us page retrieved!')
    return render_template('about.html')


# Health check endpoint.
@app.route('/healthz')
def healthz():
    return jsonify({'result': 'OK - healthy'}), 200


# Metrics endpoint.
@app.route('/metrics')
def metrics():
    connection = get_db_connection()
    post_count = connection.execute('SELECT COUNT(*) AS count FROM posts').fetchone()['count']
    connection.close()

    response = {
        'db_connection_count': get_db_connection_count(),
        'post_count': post_count,
    }
    return jsonify(response), 200


# Define the post creation functionality.
@app.route('/create', methods=('GET', 'POST'))
def create():
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']

        if not title:
            flash('Title is required!')
        else:
            connection = get_db_connection()
            connection.execute(
                'INSERT INTO posts (title, content) VALUES (?, ?)',
                (title, content),
            )
            connection.commit()
            connection.close()

            logger.info('Article "%s" created!', title)
            return redirect(url_for('index'))

    return render_template('create.html')


# Start the application on port 3111.
if __name__ == '__main__':
    app.run(host='0.0.0.0', port='3111')
