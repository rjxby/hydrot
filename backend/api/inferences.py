import logging
from fastapi import APIRouter, Depends, HTTPException
from backend.config.di import get_inference_queue, get_inference_service
from backend.services.inference_service import InferenceService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/inferences", tags=["inferences"])


@router.post("/")
def start_inference(query: str, model: str, service: InferenceService = Depends(get_inference_service), inference_queue=Depends(get_inference_queue)):
    inference = service.start_inference(query, model)
    inference_queue.send_message(inference.to_json())
    return inference.id

@router.get("/{id}")
async def get_inference(id: str, service: InferenceService = Depends(get_inference_service)):
    inf = service.get_inference(id)
    if not inf:
        raise HTTPException(status_code=404, detail="inference not found")
    return inf

@router.post("/{id}/cancel")
async def cancel_inference(id: str, service: InferenceService = Depends(get_inference_service)):
    inf = service.get_inference(id)
    if not inf:
        raise HTTPException(status_code=404, detail="not found")
    if inf.is_running():
        inf = service.cancel_inference(inf)
    return inf