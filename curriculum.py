curriculum = {
    7: {
       "subjects":[
        "Career and Technical Education",
        "Citizenship Education",
        "English",
        "General Science",
        "Information Technology",
        "Mathematics",
        "Social Studies"]

    },
    8: {
        "subjects": [
        "Career and Technical Education",
        "Citizenship Education",
        "English for Ethiopia",
        "General Science",
        "Information Technology",
        "Mathematics",
        "Social Studies"]
    },
    9: {
        "subjects": [
        "Biology",
        "Chemistry",
        "Citizenship Education",
        "Economics",
        "English",
        "Geography",
        "History",
        "Information Technology",
        "Mathematics",
        "Physics"]
    },
    10: {
        "subjects": [
        "Biology",
        "Chemistry",
        "Citizenship Education",
        "Economics",
        "English",
        "Geography",
        "History",
        "Information Technology",
        "Mathematics",
        "Physics"]
    },
    11: {
    "streams": {
        "Natural Science": [
            "English",
            "Mathematics",
            "Physics",
            "Chemistry",
            "Biology",
            "Information Technology"
        ],

        "Social Science": [
            "English",
            "Mathematics",
            "Geography",
            "History",
            "Economics",
            "Information Technology"
        ]
    }
},
    12: {
    "streams": {
        "Natural Science": [
            "English",
            "Mathematics",
            "Physics",
            "Chemistry",
            "Biology",
            "Information Technology"
        ],

        "Social Science": [
            "English",
            "Mathematics",
            "Geography",
            "History",
            "Economics",
            "Information Technology"
        ]
    }
}
}
def get_subjects(grade, stream=None):
    grade_data = curriculum.get(grade)

    if grade_data is None:
        return []

    if "subjects" in grade_data:
        return grade_data["subjects"]

    if "streams" in grade_data:
        if stream is None:
            return []

        return grade_data["streams"].get(stream, [])

    return []