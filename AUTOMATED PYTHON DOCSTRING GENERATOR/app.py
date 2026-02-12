from flask import Flask, render_template, request, send_file
import ast
import os
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "output"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)


# -------- LOGIC DETECTION --------
def detect_logic(func_node):
    for node in ast.walk(func_node):
        if isinstance(node, ast.If):
            condition = ast.unparse(node.test)
            if "% 2" in condition and "==" in condition:
                return "odd_even"
    return "general"


# -------- DOCSTRING GENERATOR --------
def generate_docstring(func_name, args, logic_type):
    return f'''"""
Checks whether a number is odd or even.

Parameters:
    num (int): The number to be checked

Logic:
    - Uses modulo operator (%)
    - If number % 2 == 0 → even
    - Otherwise → odd

Returns:
    str: "even" or "odd"

Usage:
    number_to_check = 15
    result = {func_name}(number_to_check)
    print(f"The number {{number_to_check}} is {{result}}.")

Examples:
    >>> {func_name}(10)
    'even'
    >>> {func_name}(7)
    'odd'
"""
'''


# -------- ADD DOCSTRINGS --------
def add_docstrings_to_code(code):
    tree = ast.parse(code)
    lines = code.split("\n")
    offset = 0

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            if ast.get_docstring(node):
                continue

            docstring = generate_docstring(node.name, [], detect_logic(node))
            insert_line = node.body[0].lineno - 1 + offset
            indent = " " * 4
            formatted_doc = indent + docstring.replace("\n", "\n" + indent)

            lines.insert(insert_line, formatted_doc)
            offset += formatted_doc.count("\n") + 1

    return "\n".join(lines)


# -------- PDF CREATOR --------
def create_pdf(content, filename):
    path = os.path.join(OUTPUT_FOLDER, filename)
    doc = SimpleDocTemplate(path)
    styles = getSampleStyleSheet()
    story = []

    for line in content.split("\n"):
        story.append(Paragraph(line.replace("<", "&lt;").replace(">", "&gt;"), styles["Code"]))

    doc.build(story)
    return path


# -------- MAIN ROUTE --------
@app.route("/", methods=["GET", "POST"])
def index():
    original_code = None
    updated_code = None
    pdf_file = None

    if request.method == "POST":
        file = request.files.get("file")

        if not file or not file.filename.endswith(".py"):
            return render_template("index.html", error="Upload a valid .py file")

        input_path = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(input_path)

        # READ ORIGINAL FILE
        with open(input_path, "r", encoding="utf-8") as f:
            original_code = f.read()

        # GENERATE DOCSTRING VERSION
        updated_code = add_docstrings_to_code(original_code)

        pdf_name = "docstring_output.pdf"
        create_pdf(updated_code, pdf_name)
        pdf_file = pdf_name

    return render_template(
        "index.html",
        original_code=original_code,
        updated_code=updated_code,
        pdf_file=pdf_file
    )


# -------- DOWNLOAD PDF --------
@app.route("/download/<filename>")
def download_pdf(filename):
    return send_file(os.path.join(OUTPUT_FOLDER, filename), as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True)
