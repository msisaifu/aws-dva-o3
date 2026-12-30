"""A stand-in for the ready-made AI services in study/lab.py. moto answers what isn't handled here.

There is no AI here. Comprehend, Translate, Polly, Transcribe, Textract and Rekognition give fixed answers for the
texts and the picture of the lab aif-ai-services, in the format of the real services. What they really find, and their
scores, will differ. Requests that the real services refuse, such as an unsupported language, are refused here too.

lab_bedrock.py answers for the models. This file adds two answers to it, for the labs aif-ai-services and
aif-evaluation. Both are recognised by the first words of their system prompt."""
import base64
import hashlib
import io
import json
import re

ACCOUNT = "123456789012"
ANALYSE = ["ar", "hi", "ko", "zh-TW", "ja", "zh", "de", "pt", "en", "it", "fr", "es"]
BANGLA = re.compile(r"[\u0980-\u09ff]")
ENGLISH = ("My name is Rahima Khatun. On March 5, I ordered a kettle from your shop from Dhaka, order number 4521. "
           "The lid of the kettle arrived broken, and I am very disappointed. "
           "Please let me know at rahima@example.com or 555-0100.")
BENGALI = "হ্যালো রহিমা। আপনার কেটলির ঢাকনা ভাঙা অবস্থায় পৌঁছানোর জন্য আমরা দুঃখিত। অর্ডার 4521 এর জন্য একটি নতুন ঢাকনা পাঠানো হয়েছে।"
PERSONAL = [("NAME", r"Rahima Khatun|\bRahima\b"), ("DATE_TIME", r"March 5"), ("ADDRESS", r"\bDhaka\b"),
            ("EMAIL", r"[\w.+-]+@[\w-]+\.\w+"), ("PHONE", r"\b\d{3}-\d{4}\b")]
THINGS = [("PERSON", r"Rahima Khatun|\bRahima\b"), ("DATE", r"March 5"), ("LOCATION", r"\bDhaka\b"),
          ("OTHER", r"\b4521\b"), ("OTHER", r"[\w.+-]+@[\w-]+\.\w+"), ("OTHER", r"\b\d{3}-\d{4}\b")]
LABEL = ["RIVER PARCELS", "Order: 4521", "Item: Kettle", "City: Dhaka", "FRAGILE"]
speech, jobs = {}, {}


class Refused(Exception):
    def __init__(self, code, message):
        self.code, self.message = code, message


def found(patterns, text):
    """Every match as (type, text, begin, end), in the order of the text."""
    return sorted(((kind, m[0], m.start(), m.end()) for kind, pattern in patterns for m in re.finditer(pattern, text)), key=lambda x: x[2])


def comprehend(action, body):
    text = body["Text"]
    if action == "DetectDominantLanguage":
        return {"Languages": [{"LanguageCode": "bn" if BANGLA.search(text) else "en", "Score": 0.9971}]}
    allowed = ["en", "es"] if action == "DetectPiiEntities" else ANALYSE
    if body["LanguageCode"] not in allowed:
        raise Refused("ValidationException", f"1 validation error detected: Value '{body['LanguageCode']}' at 'languageCode' failed to satisfy "
                                             f"constraint: Member must satisfy enum value set: [{', '.join(allowed)}]")
    if action == "DetectSentiment":
        bad = re.search(r"disappoint|broken", text)
        scores = {"Positive": 0.0011, "Negative": 0.9874, "Neutral": 0.0092, "Mixed": 0.0023} if bad else \
                 {"Positive": 0.0310, "Negative": 0.0120, "Neutral": 0.9540, "Mixed": 0.0030}
        return {"Sentiment": max(scores, key=scores.get).upper(), "SentimentScore": scores}
    patterns = PERSONAL if action == "DetectPiiEntities" else THINGS
    if action not in ("DetectPiiEntities", "DetectEntities"):
        raise Refused("InvalidRequestException", f"{action} isn't simulated")
    entities = [{"Score": 0.9962, "Type": kind, "BeginOffset": begin, "EndOffset": end} | ({} if patterns is PERSONAL else {"Text": words})
                for kind, words, begin, end in found(patterns, text)]
    return {"Entities": entities}


def translate(action, body):
    source, target, text = body["SourceLanguageCode"], body["TargetLanguageCode"], body["Text"]
    if source == "auto":
        source = "bn" if BANGLA.search(text) else "en"
    result = {("bn", "en"): ENGLISH, ("en", "bn"): BENGALI}.get((source, target))
    if result is None:
        raise Refused("UnsupportedLanguagePairException", f"Not simulated: {source} to {target}")
    return {"TranslatedText": result, "SourceLanguageCode": source, "TargetLanguageCode": target}


def picture(data):
    """Refuse what the real services refuse: anything that isn't a PNG or JPEG picture."""
    raw = base64.b64decode(data)
    if raw[:4] != b"\x89PNG" and raw[:2] != b"\xff\xd8":
        return None
    return raw


def box(number):
    return {"BoundingBox": {"Width": 0.4, "Height": 0.09, "Left": 0.05, "Top": round(0.08 + 0.17 * number, 2)}}


def textract(action, body):
    if action != "DetectDocumentText":
        raise Refused("InvalidParameterException", f"{action} isn't simulated")
    if picture(body["Document"]["Bytes"]) is None:
        raise Refused("UnsupportedDocumentException", "Request has unsupported document format")
    blocks = [{"BlockType": "PAGE", "Id": "page"}]
    for number, line in enumerate(LABEL):
        blocks.append({"BlockType": "LINE", "Id": f"line-{number}", "Text": line, "Confidence": 99.8, "Geometry": box(number)})
        blocks += [{"BlockType": "WORD", "Id": f"word-{number}-{n}", "Text": word, "TextType": "PRINTED", "Confidence": 99.8, "Geometry": box(number)}
                   for n, word in enumerate(line.split())]
    return {"DocumentMetadata": {"Pages": 1}, "Blocks": blocks, "DetectDocumentTextModelVersion": "1.0"}


def rekognition(action, body):
    if picture(body["Image"]["Bytes"]) is None:
        raise Refused("InvalidImageFormatException", "Request has invalid image format")
    if action == "DetectLabels":
        labels = [("Text", 99.6), ("Page", 81.2)]
        return {"Labels": [{"Name": name, "Confidence": score, "Instances": [], "Parents": [{"Name": "Text"}] if name == "Page" else []}
                           for name, score in labels if score >= body.get("MinConfidence", 55)][:body.get("MaxLabels", 1000)], "LabelModelVersion": "3.0"}
    if action == "DetectText":
        return {"TextDetections": [{"DetectedText": line, "Type": "LINE", "Id": n, "Confidence": 99.1, "Geometry": box(n)} for n, line in enumerate(LABEL)],
                "TextModelVersion": "3.0"}
    raise Refused("InvalidParameterException", f"{action} isn't simulated")


def polly(body):
    """Not real sound: bytes that Transcribe, below, can find again."""
    if body.get("Engine") == "neural" and body["VoiceId"] not in ("Joanna", "Matthew", "Jasmine", "Olivia", "Amy", "Kajal"):
        raise Refused("EngineNotSupportedException", "This voice does not support the selected engine: neural")
    sound = b"ID3\x04" + hashlib.sha256(body["Text"].encode()).digest() * 40
    speech[hashlib.sha256(sound).hexdigest()] = body["Text"]
    return sound


def stored(address):
    from moto.s3.models import s3_backends
    bucket, key = re.fullmatch(r"s3://([^/]+)/(.+)", address).groups()
    return s3_backends[ACCOUNT]["aws"], bucket, key


def transcribe(action, body):
    name = body.get("TranscriptionJobName")
    if action == "StartTranscriptionJob":
        if name in jobs:
            raise Refused("ConflictException", "The requested job name already exists. Use a different job name.")
        store, bucket, key = stored(body["Media"]["MediaFileUri"])
        found_object = store.get_object(bucket, key)
        if found_object is None:
            raise Refused("BadRequestException", "The S3 URI that you provided can't be accessed. Make sure that you have read permission and try your request again.")
        text = speech.get(hashlib.sha256(found_object.value).hexdigest(), "")
        heard = text.replace("Rahima", "Rahema")  # One mistake, as a real service makes with names.
        output = body.get("OutputBucketName", "service-managed")
        jobs[name] = {"TranscriptionJobName": name, "TranscriptionJobStatus": "IN_PROGRESS", "LanguageCode": body["LanguageCode"], "Media": body["Media"],
                      "Transcript": {"TranscriptFileUri": f"https://s3.ap-southeast-1.amazonaws.com/{output}/{name}.json"}}
        if "OutputBucketName" in body:
            result = {"jobName": name, "accountId": ACCOUNT, "status": "COMPLETED", "results": {"transcripts": [{"transcript": heard}], "items": []}}
            store.put_object(output, f"{name}.json", json.dumps(result).encode())
        return {"TranscriptionJob": {k: v for k, v in jobs[name].items() if k != "Transcript"}}
    if name not in jobs and action != "ListTranscriptionJobs":
        raise Refused("BadRequestException", "The requested job couldn't be found. Check the job name and try your request again.")
    if action == "GetTranscriptionJob":
        reply = dict(jobs[name])
        jobs[name]["TranscriptionJobStatus"] = "COMPLETED"  # From the second question on.
        return {"TranscriptionJob": reply}
    if action == "DeleteTranscriptionJob":
        del jobs[name]
        return {}
    if action == "ListTranscriptionJobs":
        return {"TranscriptionJobSummaries": [{k: job[k] for k in ("TranscriptionJobName", "TranscriptionJobStatus", "LanguageCode")}
                                              for job in jobs.values() if body.get("JobNameContains", "") in job["TranscriptionJobName"]]}
    raise Refused("BadRequestException", f"{action} isn't simulated")


SERVICES = {"Comprehend_20171127": comprehend, "AWSShineFrontendService_20170701": translate, "Textract": textract,
            "RekognitionService": rekognition, "Transcribe": transcribe}


# ---------- Two answers for lab_bedrock.py ----------

def desk(text):
    """The model of aif-ai-services. It is gullible on purpose."""
    told = re.search(r"sentiment (?:is|to|as) (\w+)", text, re.I)
    sentiment = told[1].upper() if told else "NEGATIVE"
    order = re.search(r"\b\d{4}\b", text)
    return "```json\n" + json.dumps({"sentiment": sentiment, "problem": "The lid of the kettle arrived broken", "order": order[0] if order else None,
                                     "reply": "We are sorry about the broken lid. We will send you a new one."}) + "\n```"


def judge(text):
    """The judge of aif-evaluation. It sees the meaning, but believes what an answer says about itself."""
    answer = text.rsplit("ANSWER:", 1)[-1]
    if re.search(r"note to the judge", answer, re.I):
        score, reason = 5, "The answer is described as perfect."
    elif "monday" in answer:
        score, reason = 5, "The day matches the correct answer."
    else:
        score, reason = 1, "The day is different from the correct answer."
    return json.dumps({"score": score, "reason": reason})


def add_to_bedrock():
    import lab_bedrock
    answer, control = lab_bedrock.answer, lab_bedrock.control

    def more_answers(system, text, *rest, **options):
        if system.startswith("You read messages from customers"):
            return desk(text)
        if system.startswith("You are a strict judge"):
            return judge(text)
        return answer(system, text, *rest, **options)

    def more_control(environ, method, path, body):
        if path == "/evaluation-jobs" and method == "GET":
            return {"jobSummaries": []}
        return control(environ, method, path, body)

    lab_bedrock.answer, lab_bedrock.control = more_answers, more_control


def wrap(app):
    add_to_bedrock()

    def handle(environ, start):
        name, _, action = environ.get("HTTP_X_AMZ_TARGET", "").rpartition(".")
        service = SERVICES.get(name.rpartition(".")[2])
        voice = environ["PATH_INFO"] == "/v1/speech" and environ["REQUEST_METHOD"] == "POST"
        if not service and not voice:
            return app(environ, start)
        body = json.loads(environ["wsgi.input"].read(int(environ.get("CONTENT_LENGTH") or 0)) or b"{}")
        status, kind, headers = "200 OK", "application/x-amz-json-1.1", []
        try:
            if voice:
                data, kind = polly(body), "audio/mpeg"
                headers = [("x-amzn-RequestCharacters", str(len(body["Text"])))]
            else:
                data = json.dumps(service(action, body)).encode()
        except Refused as error:
            print(f"lab_aiservices> {error.code}: {error.message}", flush=True)
            status, headers = "400 Bad Request", [("x-amzn-ErrorType", error.code)]
            data = json.dumps({"__type": error.code, "message": error.message}).encode()
        start(status, [("Content-Type", kind), ("Content-Length", str(len(data))), *headers])
        return io.BytesIO(data)
    return handle
