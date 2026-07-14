from nltk import CFG

_GRAMMAR_TEXT = r"""
S -> GREETING QUERY | QUERY

GREETING -> "hello" | "hi" | "hey" | "good" "morning" | "good" "afternoon"

QUERY -> ADMISSION_Q | FEE_Q | TIMETABLE_Q | EXAM_Q | GRAD_Q
QUERY -> ACCOMMODATION_Q | LIBRARY_Q | PORTAL_Q | DEAN_Q
QUERY -> TRANSFER_Q | INTERNSHIP_Q | COURSE_Q | REGISTRATION_Q
QUERY -> TRANSCRIPT_Q | RESULT_Q | ABOUT_TOPIC | REQUEST_INFO

ADMISSION_Q -> "what" "are" "the" "admission" "requirements"
ADMISSION_Q -> "how" "to" "apply" "for" COMPSCI
ADMISSION_Q -> "what" "is" "the" "cutoff" "point" "for" COMPSCI
ADMISSION_Q -> "when" "are" "admissions" "opening"
ADMISSION_Q -> "can" "i" "transfer" "to" COMPSCI
ADMISSION_Q -> "what" "do" "i" "need" "to" "join" COMPSCI

FEE_Q -> "how" "much" "are" "the" "school" "fees"
FEE_Q -> "what" "is" "the" "fee" "structure" "for" COMPSCI
FEE_Q -> "when" "is" "the" "fee" "payment" "deadline"
FEE_Q -> "how" "to" "pay" "fees"
FEE_Q -> "what" "are" "the" "additional" "levies"

TIMETABLE_Q -> "when" "is" "the" "timetable" "released"
TIMETABLE_Q -> "where" "to" "find" "the" "class" "timetable"
TIMETABLE_Q -> "how" "to" "access" "the" "timetable"
TIMETABLE_Q -> "what" "time" "does" "the" "lecture" "start"

EXAM_Q -> "when" "are" "the" "exams"
EXAM_Q -> "how" "to" "apply" "for" "retake"
EXAM_Q -> "what" "is" "the" "exam" "timetable"
EXAM_Q -> "where" "to" "check" "exam" "results"

GRAD_Q -> "when" "is" "graduation"
GRAD_Q -> "what" "are" "the" "graduation" "requirements"
GRAD_Q -> "how" "to" "apply" "for" "graduation"
GRAD_Q -> "when" "is" "the" "graduation" "ceremony"

ACCOMMODATION_Q -> "how" "to" "apply" "for" "hostel"
ACCOMMODATION_Q -> "what" "are" "the" "hostel" "fees"
ACCOMMODATION_Q -> "when" "does" "accommodation" "open"
ACCOMMODATION_Q -> "where" "is" "the" "hostel" "located"

LIBRARY_Q -> "when" "does" "the" "library" "open"
LIBRARY_Q -> "how" "to" "borrow" "books"
LIBRARY_Q -> "what" "are" "the" "library" "hours"

PORTAL_Q -> "how" "to" "log" "in" "to" "the" "student" "portal"
PORTAL_Q -> "what" "is" "the" "portal" "url"
PORTAL_Q -> "how" "to" "reset" "portal" "password"

DEAN_Q -> "who" "is" "the" "dean"
DEAN_Q -> "who" "is" "the" "current" "dean"
DEAN_Q -> "who" "is" "the" "chair" "of" "department"

TRANSFER_Q -> "how" "to" "transfer" "to" COMPSCI
TRANSFER_Q -> "what" "are" "the" "transfer" "requirements"

INTERNSHIP_Q -> "how" "to" "apply" "for" "internship"
INTERNSHIP_Q -> "where" "to" "find" "internship" "opportunities"

COURSE_Q -> "what" "courses" "are" "offered"
COURSE_Q -> "what" "are" "the" COMPSCI "courses"
COURSE_Q -> "how" "many" "units" "are" "required"

REGISTRATION_Q -> "how" "to" "register" "for" "courses"
REGISTRATION_Q -> "when" "is" "registration" "opening"
REGISTRATION_Q -> "how" "to" "add" "or" "drop" "a" "course"

TRANSCRIPT_Q -> "how" "to" "get" "a" "transcript"
TRANSCRIPT_Q -> "how" "long" "does" "transcript" "take"

RESULT_Q -> "how" "to" "check" "results"
RESULT_Q -> "when" "are" "results" "released"
RESULT_Q -> "where" "to" "view" "semester" "results"

ABOUT_TOPIC -> "tell" "me" "about" TOPIC
ABOUT_TOPIC -> "i" "want" "to" "know" "about" TOPIC
ABOUT_TOPIC -> "can" "you" "tell" "me" "about" TOPIC

REQUEST_INFO -> "i" "need" "information" "about" TOPIC
REQUEST_INFO -> "what" "can" "you" "tell" "me"

TOPIC -> "computer" "science" | "the" "school" | "the" "department"

COMPSCI -> "computer" "science" | "information" "technology"
"""

_CATEGORY_MAP = {
    "ADMISSION_Q": "admission",
    "FEE_Q": "fees",
    "TIMETABLE_Q": "timetable",
    "EXAM_Q": "exams",
    "GRAD_Q": "graduation",
    "ACCOMMODATION_Q": "accommodation",
    "LIBRARY_Q": "library",
    "PORTAL_Q": "portal",
    "DEAN_Q": "dean",
    "TRANSFER_Q": "transfer",
    "INTERNSHIP_Q": "internship",
    "COURSE_Q": "courses",
    "REGISTRATION_Q": "registration",
    "TRANSCRIPT_Q": "transcripts",
    "RESULT_Q": "results",
    "ABOUT_TOPIC": "general",
    "REQUEST_INFO": "general",
}

grammar: CFG | None = None


def load_grammar():
    global grammar
    grammar = CFG.fromstring(_GRAMMAR_TEXT)


def get_grammar() -> CFG:
    global grammar
    if grammar is None:
        load_grammar()
    return grammar


def get_category_map() -> dict[str, str]:
    return dict(_CATEGORY_MAP)
