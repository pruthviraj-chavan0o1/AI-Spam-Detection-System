from database import db


class EmailHistory(db.Model):
    __tablename__ = "email_history"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    gmail_message_id = db.Column(db.String(255))
    action = db.Column(db.String(100))

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )
    