import os
import uuid
from werkzeug.utils import secure_filename

from flask import Flask, request, jsonify,send_from_directory
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    jwt_required,
    get_jwt_identity
)
from config import Config
from models import db, User,Post

app = Flask(__name__)
app.config.from_object(Config)

os.makedirs(
    app.config["UPLOAD_FOLDER"],
    exist_ok=True
)

db.init_app(app)
jwt = JWTManager(app)

with app.app_context():
    db.create_all()


# REGISTER
@app.route('/register', methods=['POST'])
def register():
    data = request.json

    if User.query.filter_by(username=data['username']).first():
        return jsonify({"message": "Username already exists"}), 400

    if User.query.filter_by(email=data['email']).first():
        return jsonify({"message": "Email already exists"}), 400

    user = User(
        email=data['email'],
        username=data['username'],
        gender=data['gender'],
        age=data['age']
    )

    user.set_password(data['password'])

    db.session.add(user)
    db.session.commit()

    return jsonify({"message": "Account created successfully"}), 201


# LOGIN
@app.route('/login', methods=['POST'])
def login():
    data = request.json

    user = User.query.filter_by(username=data['username']).first()

    if not user or not user.check_password(data['password']):
        return jsonify({"message": "Invalid credentials"}), 401

    token = create_access_token(identity=str(user.id))

    return jsonify({
        "token": token,
        "username": user.username
    })


# GET PROFILE
@app.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    user_id = get_jwt_identity()

    user = User.query.get(int(user_id))

    return jsonify({
        "username": user.username,
        "name": user.name,
        "bio": user.bio,
        "caption": user.caption,
        "email": user.email,
        "gender": user.gender,
        "age": user.age
    })


# UPDATE PROFILE
@app.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    user_id = get_jwt_identity()

    user = User.query.get(int(user_id))

    data = request.json

    user.name = data.get('name', user.name)
    user.bio = data.get('bio', user.bio)
    user.caption = data.get('caption', user.caption)

    db.session.commit()

    return jsonify({"message": "Profile updated successfully"})

#UPLOAD POST
@app.route("/posts", methods=["POST"])
@jwt_required()
def create_post():

    user_id = int(get_jwt_identity())

    if "photo" not in request.files:
        return jsonify({
            "message": "Photo required"
        }), 400

    photo = request.files["photo"]

    caption = request.form.get(
        "caption",
        ""
    )
    filename = f"{uuid.uuid4()}_{secure_filename(photo.filename)}"

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        filename
    )

    photo.save(filepath)

    post = Post(
        image_url=filename,
        caption=caption,
        user_id=user_id
    )

    db.session.add(post)
    db.session.commit()

    return jsonify({
        "message": "Post created",
        "post_id": post.id
    }), 201

#Serve Images

@app.route("/uploads/<filename>", methods=["GET"])
def uploaded_file(filename):

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename
    )
#Get All Posts
@app.route("/posts", methods=["GET"])
def get_posts():

    posts = Post.query.order_by(
        Post.created_at.desc()
    ).all()

    result = []

    for post in posts:

        result.append({
            "id": post.id,
            "image": f"http://127.0.0.1:5000/uploads/{post.image_url}",
            "caption": post.caption,
            "username": post.user.username,
            "created_at": str(post.created_at)
        })

    return jsonify(result)

#Get My Posts

@app.route("/my-posts", methods=["GET"])
@jwt_required()
def my_posts():

    user_id = int(
        get_jwt_identity()
    )

    posts = Post.query.filter_by(
        user_id=user_id
    ).all()

    result = []

    for post in posts:

        result.append({
            "id": post.id,
            "image": f"http://127.0.0.1:5000/uploads/{post.image_url}",
            "caption": post.caption
        })

    return jsonify(result)

if __name__ == '__main__':
    app.run(debug=True)