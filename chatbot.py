import sqlite3
from flask import Flask, request, jsonify, render_template_string
import openai

# OPTIONAL: add your OpenAI key
openai.api_key = "YOUR_OPENAI_API_KEY"

app = Flask(__name__)

# -------------------------
# DATABASE
# -------------------------
conn = sqlite3.connect("knowledge.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS qa(
id INTEGER PRIMARY KEY AUTOINCREMENT,
question TEXT,
answer TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS admins(
username TEXT,
password TEXT
)
""")

conn.commit()

# default admin
cursor.execute("INSERT OR IGNORE INTO admins VALUES('admin','admin123')")
conn.commit()


# -------------------------
# AI RESPONSE
# -------------------------
def ai_response(message):

    # search database first
    cursor.execute("SELECT answer FROM qa WHERE question LIKE ?",('%'+message+'%',))
    result = cursor.fetchone()

    if result:
        return result[0]

    try:
        response = openai.ChatCompletion.create(
            model="gpt-4o-mini",
            messages=[{"role":"user","content":message}]
        )

        return response.choices[0].message.content

    except:
        return "Sorry, AI service unavailable."


# -------------------------
# HTML UI
# -------------------------
HTML = """
<!DOCTYPE html>
<html>
<head>
<title>College AI Assistant</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>

body{
font-family:Arial;
background:#eef2ff;
display:flex;
flex-direction:column;
align-items:center;
}

#chat{
width:380px;
height:520px;
background:white;
border-radius:10px;
box-shadow:0 10px 30px rgba(0,0,0,0.1);
display:flex;
flex-direction:column;
margin-top:30px;
}

#messages{
flex:1;
overflow:auto;
padding:15px;
}

.msg{
margin:8px 0;
padding:10px;
border-radius:8px;
max-width:80%;
}

.user{
background:#4a7dff;
color:white;
margin-left:auto;
}

.bot{
background:#f1f3ff;
}

#inputArea{
display:flex;
border-top:1px solid #ddd;
}

input{
flex:1;
padding:10px;
border:none;
outline:none;
}

button{
padding:10px;
border:none;
background:#4a7dff;
color:white;
cursor:pointer;
}

#admin{
margin-top:20px;
background:white;
padding:15px;
border-radius:10px;
width:380px;
box-shadow:0 5px 15px rgba(0,0,0,0.1);
}

</style>
</head>

<body>

<h2>🎓 College AI Assistant</h2>

<div id="chat">
<div id="messages"></div>

<div id="inputArea">
<input id="msg" placeholder="Ask something...">
<button onclick="send()">Send</button>
<button onclick="voice()">🎤</button>
</div>
</div>

<div id="admin">
<h3>Admin Login</h3>
<input id="user" placeholder="username">
<input id="pass" type="password" placeholder="password">
<button onclick="login()">Login</button>

<div id="panel" style="display:none">
<h4>Add Knowledge</h4>
<input id="q" placeholder="Question">
<input id="a" placeholder="Answer">
<button onclick="add()">Add</button>
</div>
</div>

<script>

function addMessage(text,cls){
let div=document.createElement("div")
div.className="msg "+cls
div.innerText=text
document.getElementById("messages").appendChild(div)
}

function send(){
let text=document.getElementById("msg").value
if(!text) return

addMessage(text,"user")

fetch("/chat",{
method:"POST",
headers:{"Content-Type":"application/json"},
body:JSON.stringify({message:text})
})
.then(r=>r.json())
.then(d=>{
addMessage(d.reply,"bot")
})

document.getElementById("msg").value=""
}

function login(){

fetch("/login",{
method:"POST",
headers:{"Content-Type":"application/json"},
body:JSON.stringify({
u:document.getElementById("user").value,
p:document.getElementById("pass").value
})
})
.then(r=>r.json())
.then(d=>{
if(d.status=="ok"){
document.getElementById("panel").style.display="block"
alert("Logged in")
}
else alert("Wrong login")
})

}

function add(){

fetch("/add",{
method:"POST",
headers:{"Content-Type":"application/json"},
body:JSON.stringify({
q:document.getElementById("q").value,
a:document.getElementById("a").value
})
})

alert("Added")
}

function voice(){

let rec = new webkitSpeechRecognition()

rec.onresult=function(e){
document.getElementById("msg").value=e.results[0][0].transcript
send()
}

rec.start()

}

</script>

</body>
</html>
"""


# -------------------------
# ROUTES
# -------------------------
@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/chat", methods=["POST"])
def chat():
    msg = request.json["message"]
    reply = ai_response(msg)
    return jsonify({"reply":reply})

@app.route("/login", methods=["POST"])
def login():
    u = request.json["u"]
    p = request.json["p"]

    cursor.execute("SELECT * FROM admins WHERE username=? AND password=?", (u,p))
    res = cursor.fetchone()

    if res:
        return jsonify({"status":"ok"})
    return jsonify({"status":"fail"})

@app.route("/add", methods=["POST"])
def add():
    q = request.json["q"]
    a = request.json["a"]

    cursor.execute("INSERT INTO qa(question,answer) VALUES(?,?)",(q,a))
    conn.commit()

    return jsonify({"status":"added"})


# -------------------------
# WHATSAPP WEBHOOK
# -------------------------
@app.route("/whatsapp", methods=["POST"])
def whatsapp():

    msg = request.form.get("Body")
    reply = ai_response(msg)

    return f"<Response><Message>{reply}</Message></Response>"


# -------------------------
# RUN
# -------------------------
if __name__ == "__main__":
    app.run(debug=True)
