import os
import asyncio
import logging
import threading

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

_client = None
_loaded = False
_lock = threading.Lock()


async def retrieve_documents(query: str):

    global _client, _loaded

    from moss import MossClient, QueryOptions

    project_id = os.getenv("MOSS_PROJECT_ID")
    project_key = os.getenv("MOSS_API_KEY")

    index_name = os.getenv(
        "MOSS_INDEX_NAME",
        "community-local-pulse"
    )

    if not project_id or not project_key:
        return {
            "status": "not_configured",
            "documents": []
        }

    if _client is None:

        _client = MossClient(
            project_id,
            project_key
        )

    if not _loaded:

        await _client.load_index(index_name)

        _loaded = True

    results = await _client.query(
        index_name,
        query,
        QueryOptions(top_k=5)
    )

    documents = []

    for document in results.docs:

        documents.append({
            "id": document.id,
            "text": document.text,
            "score": float(document.score)
        })

    return {
        "status": "success",
        "source": "Moss",
        "index": index_name,
        "documents": documents
    }


def search_transport_knowledge(query: str) -> dict:
    """
    Search the public transport knowledge base.

    Translate multilingual queries into English before
    calling this function.

    Use this tool for transport terminology, local
    place names, passenger guidance, FAQs, route
    knowledge and civic transport assistance.

    Do not use this tool as a source of live GPS,
    current bus locations or real-time arrival estimates.
    """

    try:

        with _lock:

            return asyncio.run(
                asyncio.wait_for(
                    retrieve_documents(query[:1000]),
                    timeout=20
                )
            )

    except Exception as exc:

        logger.warning(
            "Moss retrieval unavailable: %s",
            type(exc).__name__
        )

        return {
            "status": "unavailable",
            "documents": [],
            "message": (
                "Knowledge retrieval is temporarily "
                "unavailable. Use existing transport "
                "database tools where appropriate."
            )
        }