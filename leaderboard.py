# wifi leaderboard
import network
import socket
# wifi name/password and the score file
AP_NAME   = "ReactionChallenge"
AP_PASSWORD="reaction123"
SCORE_FILE   = "scores.csv"
ap=None
server   = None
# make the pico its own wifi and start the web server
def start_leaderboard():
  global ap; global server
  ap   = network.WLAN(network.AP_IF)
  ap.active(False)
  ap.config(
       essid=AP_NAME,
       password   = AP_PASSWORD

  )
  ap.active(True)
  while not ap.active(): pass
  ip=ap.ifconfig()[0]
  print("")
  print("==============================")
  print("LEADERBOARD WIFI READY"); print("WiFi Name:", AP_NAME)
  print("Password:", AP_PASSWORD); print("Open browser to:")
  print("http://" + ip); print("=============================="); print("")
  address=socket.getaddrinfo(
       "0.0.0.0",
       80
  )[0][-1]
  server=socket.socket()
  try:
       server.setsockopt(
           socket.SOL_SOCKET,

           socket.SO_REUSEADDR,
           1
       )
  except:
       pass
  server.bind(address)
  server.listen(1)
  server.setblocking(False)
  return ip
# read the csv and figure out the stats
def read_scores():
  attempts=0; correct = 0; false_starts = 0
  total_time   = 0; best_time = None
  top_scores=[]
  try:
       with open(SCORE_FILE, "r") as file:
           for line in file:

                line   = line.strip()
                if not line: continue
                parts   = line.split(",")
                if len(parts) < 6: continue
                mode   = parts[0]; difficulty = parts[1]
                result=parts[2]
                reaction   = parts[3]
                attempts += 1
                if result == "FALSE_START": false_starts += 1
                if result == "CORRECT" and reaction != "":
                   try:
                         reaction_ms=int(reaction)
                   except:
                         continue
                   correct += 1
                   total_time += reaction_ms
                   if best_time is None:

                         best_time   = reaction_ms
                   elif reaction_ms < best_time: best_time = reaction_ms
                   top_scores.append(
                         (
                            reaction_ms,
                            mode,
                            difficulty
                         )
                   )
  except OSError:
       pass
  if correct > 0:
       average   = total_time // correct
  else:
       average   = None
  top_scores.sort()
  return {

       "attempts": attempts,
       "correct": correct,
       "false_starts": false_starts,
       "best": best_time,
       "average": average,
       "top_scores": top_scores
  }
# html page
def make_page():
  stats=read_scores()
  if stats["best"] is None:
       best_text="--"
  else:
       best_text=str(stats["best"]) + " ms"
  if stats["average"] is None:
       average_text="--"
  else:

       average_text   = str(stats["average"]) + " ms"
  score_rows=""
  rank   = 1
  for score in stats["top_scores"][:10]:
       reaction_ms   = score[0]; mode = score[1]
       difficulty=score[2]
       score_rows += """
        <tr>
            <td>{}</td>
            <td>{} ms</td>
            <td>{}</td>
            <td>D{}</td>
        </tr>
        """.format(
           rank,
           reaction_ms,
           mode,
           difficulty
       )
       rank += 1
  if score_rows == "":
       score_rows = """
        <tr>
            <td colspan="4">No scores yet</td>
        </tr>
        """
  page = """<!DOCTYPE html>
<html>

<head>

    <title>Reaction Challenge</title>

    <!-- Refreshes the leaderboard every 2 seconds -->
    <meta http-equiv="refresh" content="2">

    <!-- Makes the page fit correctly on phones -->
    <meta name="viewport"
          content="width=device-width, initial-scale=1">

    <style>

        body {{
            font-family: Arial;
            text-align: center;
            margin: 20px;
        }}

        .stats {{
            margin: 20px auto;
            max-width: 500px;
        }}

        .box {{
            border: 1px solid black;
            margin: 8px;
            padding: 12px;
        }}

        table {{
            border-collapse: collapse;
            margin: auto;
            width: 100%;
            max-width: 600px;
        }}

        th, td {{
            border: 1px solid black;
            padding: 8px;
        }}

    </style>

</head>


<body>

    <h1>Reaction Challenge</h1>

    <h2>Live Leaderboard</h2>


    <div class="stats">

        <div class="box">
            <b>Best Time</b><br>
            {}
        </div>

        <div class="box">
            <b>Average Time</b><br>
            {}
        </div>

        <div class="box">
            <b>Total Attempts</b><br>
            {}
        </div>

        <div class="box">
            <b>False Starts</b><br>
            {}
        </div>

    </div>


    <h2>Top 10</h2>

    <table>

        <tr>
            <th>Rank</th>
            <th>Time</th>
            <th>Mode</th>
            <th>Difficulty</th>
        </tr>

        {}

    </table>

    <p>Leaderboard updates every 2 seconds.</p>

</body>

</html>
""".format(
       best_text,

       average_text,
       stats["attempts"],
       stats["false_starts"],
       score_rows
  )
  return page
# send the page without assuming socket sends everything at once
def send_all(client,data):
  if isinstance(data, str): data = data.encode()
  while len(data) > 0:
       sent=client.send(data)
       if sent is None or sent <= 0: break
       data=data[sent:]
# main.py calls this repeatedly so wifi does not block the game
def service_leaderboard():
  global server
  if server is None: return

  try:
       client,address = server.accept()
  except OSError:
       return
  try:
       client.setblocking(True)
       print("Browser connected:", address)
       request   = client.recv(512)
       page=make_page()
       header   = (
           "HTTP/1.1 200 OK\r\n"
           "Content-Type: text/html\r\n"
           "Connection: close\r\n"
           "\r\n"
       )
       send_all(
           client,

           header
       )
       send_all(
           client,
           page
       )
  except Exception as error:
       print(
           "Leaderboard error:",
           error
       )
  finally:
       client.close()
