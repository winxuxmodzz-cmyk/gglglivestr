from flask import Flask, render_template, request, jsonify, flash, redirect
from werkzeug.utils import secure_filename
import subprocess
import os

app = Flask(__name__)
app.secret_key = "super_secret_key_pro"

# Max Upload Size: 500 MB (Er theke boro video error dibe)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024 

UPLOAD_VIDEO = 'static/videos'
os.makedirs(UPLOAD_VIDEO, exist_ok=True)

stream_process = None

@app.route('/')
def dashboard():
    videos = os.listdir(UPLOAD_VIDEO)
    is_streaming = stream_process is not None and stream_process.poll() is None
    return render_template('dashboard.html', videos=videos, is_streaming=is_streaming)

@app.route('/upload', methods=['POST'])
def upload():
    file = request.files.get('file')
    if not file or file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    filename = secure_filename(file.filename)
    ext = filename.rsplit('.', 1)[-1].lower()
    
    if ext in {'mp4', 'mkv', 'avi', 'mov'}:
        file_path = os.path.join(UPLOAD_VIDEO, filename)
        file.save(file_path)
        return jsonify({"success": True}), 200
        
    return jsonify({"error": "Invalid format!"}), 400

@app.route('/start_stream', methods=['POST'])
def start_stream():
    global stream_process
    
    video_file = request.form.get('video_file')
    stream_key = request.form.get('stream_key')
    
    if not video_file or not stream_key:
        flash("Video ebong Stream Key dorkar!", "danger")
        return redirect('/')

    video_path = f"{UPLOAD_VIDEO}/{video_file}"
    youtube_url = f"rtmp://a.rtmp.youtube.com/live2/{stream_key}"
    
    # Railway server er jonno low-CPU FFmpeg command
    command = [
        'ffmpeg', '-re', '-stream_loop', '-1', '-i', video_path,
        '-c:v', 'libx264', '-preset', 'ultrafast', '-threads', '1', # CPU limit kora hoyeche
        '-b:v', '2500k', '-maxrate', '2500k', '-bufsize', '5000k',
        '-pix_fmt', 'yuv420p', '-g', '60',
        '-c:a', 'aac', '-b:a', '128k', '-ar', '44100',
        '-f', 'flv', youtube_url
    ]

    if stream_process is None or stream_process.poll() is not None:
        # Stream background-e start hobe
        stream_process = subprocess.Popen(command)
        flash(f"Stream Started! Video: {video_file}", "success")
    else:
        flash("Ekta stream already cholche!", "warning")
    
    return redirect('/')

@app.route('/stop_stream', methods=['POST'])
def stop_stream():
    global stream_process
    if stream_process and stream_process.poll() is None:
        stream_process.terminate()
        stream_process.wait() # Properly kill howa porjonto wait korbe
        stream_process = None
        flash("Stream Stopped.", "danger")
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True, threaded=True)
