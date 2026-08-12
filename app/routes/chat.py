from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Conversation, Message
from app.schemas import ChatRequest, ChatResponse, HistoryResponse, MessageOut
from app.services.ai_service import get_ai_reply, AIServiceError

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def send_message(payload: ChatRequest, db: Session = Depends(get_db)):
    """
    Send a user message, get an AI reply, and persist both to the database.
    Starts a new conversation if conversation_id is not provided.
    """
    # Find or create the user
    user = db.query(User).filter(User.name == payload.name).first()
    if not user:
        user = User(name=payload.name)
        db.add(user)
        db.commit()
        db.refresh(user)

    # Find or create the conversation
    if payload.conversation_id:
        conversation = (
            db.query(Conversation)
            .filter(Conversation.id == payload.conversation_id, Conversation.user_id == user.id)
            .first()
        )
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found for this user.")
    else:
        conversation = Conversation(user_id=user.id)
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    # Save the user's message
    user_message = Message(conversation_id=conversation.id, sender="user", content=payload.message)
    db.add(user_message)
    db.commit()

    # Build history for context (chronological order)
    past_messages = (
        db.query(Message)
        .filter(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.asc())
        .all()
    )
    history = [{"sender": m.sender, "content": m.content} for m in past_messages[:-1]]

    # Call the AI provider, handling failure gracefully
    try:
        reply_text = get_ai_reply(payload.message, history)
    except AIServiceError as e:
        # Still store a record of the failure so it shows in history
        error_message = Message(
            conversation_id=conversation.id,
            sender="ai",
            content="Sorry, I couldn't process that right now. Please try again shortly.",
        )
        db.add(error_message)
        db.commit()
        raise HTTPException(status_code=502, detail=f"AI provider error: {e}")

    # Save the AI's reply
    ai_message = Message(conversation_id=conversation.id, sender="ai", content=reply_text)
    db.add(ai_message)
    db.commit()

    all_messages = (
        db.query(Message)
        .filter(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.asc())
        .all()
    )

    return ChatResponse(
        conversation_id=conversation.id,
        reply=reply_text,
        messages=[MessageOut.model_validate(m) for m in all_messages],
    )


@router.get("/history/{conversation_id}", response_model=HistoryResponse)
def get_history(conversation_id: int, db: Session = Depends(get_db)):
    """Fetch the full message history for a conversation."""
    conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    messages = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
        .all()
    )

    return HistoryResponse(
        conversation_id=conversation.id,
        user_name=conversation.user.name,
        messages=[MessageOut.model_validate(m) for m in messages],
    )


@router.delete("/history/{message_id}")
def delete_message(message_id: int, db: Session = Depends(get_db)):
    """Delete a single message by id (optional endpoint)."""
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found.")

    db.delete(message)
    db.commit()
    return {"detail": "Message deleted", "id": message_id}
