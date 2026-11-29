from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import get_db
from models import Route, Journey
from gps_api import get_latest_location

router = APIRouter(
    prefix="/api/voice",
    tags=["Multilingual Voice Assistant"]
)

SUPPORTED_LANGUAGES = ["en", "kn", "hi", "ml"]

MESSAGES = {
    "en": {
        "not_found": "I could not identify the bus route.",
        "no_bus": "There are no active buses on this route.",
        "stale": "Bus {bus} is active, but its location is outdated.",
        "waiting": "Bus {bus} is waiting for GPS updates.",
        "near": "Bus {bus} was recently located near {stop}.",
        "moving": "Bus {bus} has a recent location update.",
        "next": "The next stop is {stop}.",
        "eta": "Estimated arrival at the next stop is {eta} minutes.",
        "unknown_eta": "Arrival time is currently unavailable.",
        "route": "This route travels from {source} to {destination}.",
        "unsupported": "Please ask about bus location, route or arrival time."
    },

    "kn": {
        "not_found": "ಬಸ್ ಮಾರ್ಗವನ್ನು ಗುರುತಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.",
        "no_bus": "ಈ ಮಾರ್ಗದಲ್ಲಿ ಯಾವುದೇ ಸಕ್ರಿಯ ಬಸ್ ಇಲ್ಲ.",
        "stale": "ಬಸ್ {bus} ಸಕ್ರಿಯವಾಗಿದೆ, ಆದರೆ ಸ್ಥಳದ ಮಾಹಿತಿ ಹಳೆಯದಾಗಿದೆ.",
        "waiting": "ಬಸ್ {bus} ನ ಸ್ಥಳದ ಮಾಹಿತಿಗಾಗಿ ಕಾಯಲಾಗುತ್ತಿದೆ.",
        "near": "ಬಸ್ {bus} ಇತ್ತೀಚೆಗೆ {stop} ಬಳಿ ಇತ್ತು.",
        "moving": "ಬಸ್ {bus} ನ ಇತ್ತೀಚಿನ ಸ್ಥಳದ ಮಾಹಿತಿ ಲಭ್ಯವಿದೆ.",
        "next": "ಮುಂದಿನ ನಿಲ್ದಾಣ {stop}.",
        "eta": "ಮುಂದಿನ ನಿಲ್ದಾಣ ತಲುಪಲು ಸುಮಾರು {eta} ನಿಮಿಷಗಳು ಬೇಕಾಗಬಹುದು.",
        "unknown_eta": "ಆಗಮನದ ಸಮಯದ ಮಾಹಿತಿ ಸದ್ಯ ಲಭ್ಯವಿಲ್ಲ.",
        "route": "ಈ ಮಾರ್ಗವು {source} ನಿಂದ {destination} ವರೆಗೆ ಸಾಗುತ್ತದೆ.",
        "unsupported": "ದಯವಿಟ್ಟು ಬಸ್ ಸ್ಥಳ, ಮಾರ್ಗ ಅಥವಾ ಆಗಮನದ ಸಮಯದ ಬಗ್ಗೆ ಕೇಳಿ."
    },

    "hi": {
        "not_found": "बस का मार्ग पहचान नहीं सका।",
        "no_bus": "इस मार्ग पर कोई सक्रिय बस नहीं है।",
        "stale": "बस {bus} सक्रिय है, लेकिन स्थान की जानकारी पुरानी है।",
        "waiting": "बस {bus} की जीपीएस जानकारी का इंतजार है।",
        "near": "बस {bus} हाल ही में {stop} के पास थी।",
        "moving": "बस {bus} के स्थान की हाल की जानकारी उपलब्ध है।",
        "next": "अगला स्टॉप {stop} है।",
        "eta": "अगले स्टॉप तक पहुँचने में लगभग {eta} मिनट लग सकते हैं।",
        "unknown_eta": "आगमन का समय अभी उपलब्ध नहीं है।",
        "route": "यह मार्ग {source} से {destination} तक जाता है।",
        "unsupported": "कृपया बस के स्थान, मार्ग या आगमन के समय के बारे में पूछें।"
    },

    "ml": {
        "not_found": "ബസ് റൂട്ട് തിരിച്ചറിയാൻ കഴിഞ്ഞില്ല.",
        "no_bus": "ഈ റൂട്ടിൽ സജീവമായ ബസുകളില്ല.",
        "stale": "ബസ് {bus} സജീവമാണ്, എന്നാൽ ലൊക്കേഷൻ വിവരം പഴയതാണ്.",
        "waiting": "ബസ് {bus} ന്റെ ജിപിഎസ് വിവരത്തിനായി കാത്തിരിക്കുന്നു.",
        "near": "ബസ് {bus} അടുത്തിടെ {stop} ന് സമീപത്തായിരുന്നു.",
        "moving": "ബസ് {bus} ന്റെ സമീപകാല ലൊക്കേഷൻ ലഭ്യമാണ്.",
        "next": "അടുത്ത സ്റ്റോപ്പ് {stop} ആണ്.",
        "eta": "അടുത്ത സ്റ്റോപ്പിൽ എത്താൻ ഏകദേശം {eta} മിനിറ്റ് വേണ്ടിവരും.",
        "unknown_eta": "എത്തിച്ചേരുന്ന സമയം ഇപ്പോൾ ലഭ്യമല്ല.",
        "route": "ഈ റൂട്ട് {source} മുതൽ {destination} വരെയാണ്.",
        "unsupported": "ബസിന്റെ സ്ഥലം, റൂട്ട് അല്ലെങ്കിൽ എത്തിച്ചേരുന്ന സമയം ചോദിക്കുക."
    }
}


class VoiceQueryRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=500
    )
    language: str = "en"
    route_number: str | None = None


def detect_intent(question):
    question = question.lower()

    keywords = {
        "eta": [
            "when", "arrival", "how long",
            "minutes", "eta", "ಎಷ್ಟು ಸಮಯ",
            "ಯಾವಾಗ", "कब", "कितना समय",
            "എപ്പോൾ", "എത്ര സമയം"
        ],
        "next_stop": [
            "next stop", "ಮುಂದಿನ",
            "अगला", "അടുത്ത"
        ],
        "location": [
            "where", "location",
            "ಎಲ್ಲಿ", "ಸ್ಥಳ",
            "कहाँ", "कहां", "स्थान",
            "എവിടെ", "സ്ഥലം"
        ],
        "route": [
            "route", "destination",
            "ಮಾರ್ಗ", "ಗಮ್ಯಸ್ಥಾನ",
            "मार्ग", "रूट",
            "റൂട്ട്", "പാത"
        ]
    }

    for intent, words in keywords.items():
        if any(word in question for word in words):
            return intent

    return "unknown"


def identify_route(db, question, route_number):
    if route_number:
        return db.query(Route).filter(
            Route.route_number ==
            route_number.strip().upper()
        ).first()

    routes = db.query(Route).all()

    question = question.casefold()

    matches = []

    for route in routes:
        if (
            route.route_number.casefold() in question
            or route.source.casefold() in question
            or route.destination.casefold() in question
        ):
            matches.append(route)

    if len(matches) == 1:
        return matches[0]

    return None


@router.get("/languages")
def get_supported_languages():
    return {
        "languages": [
            {"code": "en", "name": "English"},
            {"code": "kn", "name": "Kannada"},
            {"code": "hi", "name": "Hindi"},
            {"code": "ml", "name": "Malayalam"}
        ]
    }


@router.post("/query")
def passenger_voice_query(
    request: VoiceQueryRequest,
    db: Session = Depends(get_db)
):
    language = request.language.lower().split("-")[0]

    if language not in SUPPORTED_LANGUAGES:
        language = "en"

    messages = MESSAGES[language]

    intent = detect_intent(request.question)

    result = {
        "question": request.question,
        "language": language,
        "intent": intent,
        "route_number": None,
        "answer": "",
        "buses": []
    }

    if intent == "unknown":
        result["answer"] = messages["unsupported"]
        return result

    route = identify_route(
        db,
        request.question,
        request.route_number
    )

    if not route:
        result["answer"] = messages["not_found"]
        return result

    result["route_number"] = route.route_number

    if intent == "route":
        result["answer"] = messages["route"].format(
            source=route.source,
            destination=route.destination
        )
        return result

    journeys = db.query(Journey).filter(
        Journey.route_id == route.id,
        Journey.is_active == True
    ).all()

    if not journeys:
        result["answer"] = messages["no_bus"]
        return result

    answers = []

    for journey in journeys:

        location = get_latest_location(
            journey_id=journey.id,
            db=db
        )

        result["buses"].append(location)

        status = location.get("gps_status")

        progress = location.get(
            "journey_progress", {}
        )

        current_stop = progress.get("current_stop")
        next_stop = progress.get("next_stop")

        eta = progress.get(
            "estimated_arrival_minutes"
        )

        if status == "Stale":
            answers.append(
                messages["stale"].format(
                    bus=journey.bus_number
                )
            )
            continue

        if status != "Recent":
            answers.append(
                messages["waiting"].format(
                    bus=journey.bus_number
                )
            )
            continue

        if current_stop:
            answer = messages["near"].format(
                bus=journey.bus_number,
                stop=current_stop
            )
        else:
            answer = messages["moving"].format(
                bus=journey.bus_number
            )

        if next_stop:
            answer += " " + messages["next"].format(
                stop=next_stop
            )

        if intent == "eta":

            if eta is not None:
                answer += " " + messages["eta"].format(
                    eta=eta
                )

            else:
                answer += " " + messages["unknown_eta"]

        answers.append(answer)

    result["answer"] = " ".join(answers)

    return result