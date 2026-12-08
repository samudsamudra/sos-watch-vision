package id.soswatch.offline;

import android.Manifest;
import android.content.pm.PackageManager;
import android.graphics.*;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.View;
import android.widget.*;
import androidx.activity.ComponentActivity;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.camera.core.*;
import androidx.camera.lifecycle.ProcessCameraProvider;
import androidx.camera.view.PreviewView;
import androidx.core.content.ContextCompat;
import ai.onnxruntime.*;
import java.nio.FloatBuffer;
import java.util.*;
import java.util.concurrent.Executors;
import java.util.concurrent.ExecutorService;

public final class MainActivity extends ComponentActivity {
    private static final int SIZE = 640;
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final List<Person> tracks = new ArrayList<>();
    private OrtSession model;
    private PreviewView preview;
    private Overlay overlay;
    private TextView status;
    private TextView incidents;
    private final Map<Integer, String> pending = new LinkedHashMap<>();
    private final Set<Integer> activeAlerts = new HashSet<>();
    private int nextId = 1;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        var permission = registerForActivityResult(new ActivityResultContracts.RequestPermission(),
                granted -> { if (granted) startCamera(); else status.setText("Izinkan kamera di pengaturan aplikasi."); });
        LinearLayout screen = new LinearLayout(this);
        screen.setOrientation(LinearLayout.VERTICAL);
        screen.setBackgroundColor(Color.BLACK);
        status = new TextView(this);
        status.setTextColor(Color.WHITE);
        status.setPadding(18, 16, 18, 16);
        status.setText("SOS Watch · Offline");
        Button open = new Button(this);
        open.setText("Buka kamera");
        open.setOnClickListener(view -> {
            if (checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) startCamera();
            else permission.launch(Manifest.permission.CAMERA);
        });
        FrameLayout camera = new FrameLayout(this);
        preview = new PreviewView(this);
        preview.setScaleType(PreviewView.ScaleType.FIT_CENTER);
        overlay = new Overlay();
        camera.addView(preview, new FrameLayout.LayoutParams(-1, -1));
        camera.addView(overlay, new FrameLayout.LayoutParams(-1, -1));
        screen.addView(status);
        screen.addView(camera, new LinearLayout.LayoutParams(-1, 0, 1));
        incidents = new TextView(this);
        incidents.setTextColor(Color.WHITE);
        incidents.setBackgroundColor(0xff8e2430);
        incidents.setPadding(18, 12, 18, 12);
        incidents.setVisibility(View.GONE);
        Button reviewed = new Button(this);
        reviewed.setText("Tandai semua sudah diperiksa");
        reviewed.setOnClickListener(view -> {
            pending.clear();
            incidents.setVisibility(View.GONE);
        });
        screen.addView(incidents);
        screen.addView(reviewed);
        screen.addView(open);
        setContentView(screen);
    }

    private void startCamera() {
        status.setText("Membuka kamera…");
        var future = ProcessCameraProvider.getInstance(this);
        future.addListener(() -> {
            try {
                var provider = future.get();
                var cameraPreview = new Preview.Builder().build();
                cameraPreview.setSurfaceProvider(preview.getSurfaceProvider());
                var analysis = new ImageAnalysis.Builder()
                        .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                        .setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888).build();
                analysis.setAnalyzer(worker, this::analyze);
                provider.unbindAll();
                provider.bindToLifecycle(this, CameraSelector.DEFAULT_BACK_CAMERA, cameraPreview, analysis);
                status.setText("Kamera aktif · memuat YOLO Pose");
            } catch (Exception error) {
                status.setText("Kamera gagal dibuka: " + error.getMessage());
            }
        }, ContextCompat.getMainExecutor(this));
    }

    private void analyze(ImageProxy image) {
        try {
            var environment = OrtEnvironment.getEnvironment();
            if (model == null) {
                try (var asset = getAssets().open("pose.onnx"); var options = new OrtSession.SessionOptions()) {
                    options.setIntraOpNumThreads(2);
                    var bytes = new java.io.ByteArrayOutputStream();
                    byte[] buffer = new byte[65536];
                    int read;
                    while ((read = asset.read(buffer)) != -1) bytes.write(buffer, 0, read);
                    model = environment.createSession(bytes.toByteArray(), options);
                }
            }
            Bitmap source = image.toBitmap();
            Matrix rotation = new Matrix();
            rotation.postRotate(image.getImageInfo().getRotationDegrees());
            Bitmap frame = Bitmap.createBitmap(source, 0, 0, source.getWidth(), source.getHeight(), rotation, false);
            float scale = (float) SIZE / Math.max(frame.getWidth(), frame.getHeight());
            float width = frame.getWidth() * scale;
            float height = frame.getHeight() * scale;
            float padX = (SIZE - width) / 2, padY = (SIZE - height) / 2;
            Bitmap input = Bitmap.createBitmap(SIZE, SIZE, Bitmap.Config.ARGB_8888);
            Canvas canvas = new Canvas(input);
            canvas.drawColor(Color.rgb(114,114,114));
            canvas.drawBitmap(frame, null, new RectF(padX,padY,padX+width,padY+height), new Paint(Paint.FILTER_BITMAP_FLAG));
            int area = SIZE * SIZE;
            int[] pixels = new int[area];
            float[] channels = new float[area * 3];
            input.getPixels(pixels, 0, SIZE, 0, 0, SIZE, SIZE);
            double brightness = 0;
            int samples = 0;
            for (int y = (int) padY+8; y < padY+height; y += 16) {
                for (int x = (int) padX+8; x < padX+width; x += 16) {
                    int pixel = pixels[y*SIZE+x];
                    brightness += .2126*Color.red(pixel)+.7152*Color.green(pixel)+.0722*Color.blue(pixel);
                    samples++;
                }
            }
            boolean dark = samples > 0 && brightness / samples < 45;
            for (int index = 0; index < area; index++) {
                channels[index] = Color.red(pixels[index]) / 255f;
                channels[area + index] = Color.green(pixels[index]) / 255f;
                channels[area * 2 + index] = Color.blue(pixels[index]) / 255f;
            }
            input.recycle();
            if (frame != source) frame.recycle();
            source.recycle();
            try (var tensor = OnnxTensor.createTensor(environment, FloatBuffer.wrap(channels), new long[]{1,3,SIZE,SIZE});
                 var results = model.run(Collections.singletonMap(model.getInputNames().iterator().next(), tensor))) {
                List<float[]> rows = decode(((float[][][]) results.get(0).getValue())[0]);
                List<Person> detections = new ArrayList<>();
                long now = SystemClock.elapsedRealtime();
                tracks.removeIf(track -> now - track.seen > 800);
                Set<Person> available = new HashSet<>(tracks);
                for (float[] row : rows) {
                    RectF box = new RectF(row[0], row[1], row[2], row[3]);
                    if (!hasBody(box, row)) continue;
                    RectF normalized = new RectF((box.left-padX)/width,(box.top-padY)/height,
                            (box.right-padX)/width,(box.bottom-padY)/height);
                    Person person = null;
                    float best = .35f;
                    for (Person old : available) {
                        float overlap = overlap(old.box, normalized);
                        if (overlap > best) { best = overlap; person = old; }
                    }
                    if (person == null) { person = new Person(nextId++); tracks.add(person); }
                    available.remove(person);
                    person.box = normalized;
                    person.seen = now;
                    int level = Math.max(person.left.update(row,5,7,9,now),person.right.update(row,6,8,10,now));
                    Person result = new Person(person.id);
                    result.box = normalized;
                    result.level = level;
                    detections.add(result);
                }
                runOnUiThread(() -> {
                    overlay.people = detections;
                    overlay.aspect = width / height;
                    overlay.invalidate();
                    Set<Integer> current = new HashSet<>();
                    Set<Integer> visible = new HashSet<>();
                    for (Person person : detections) {
                        visible.add(person.id);
                        if (person.level != 4) continue;
                        current.add(person.id);
                        if (!activeAlerts.contains(person.id)) {
                            pending.putIfAbsent(person.id, java.text.DateFormat.getTimeInstance().format(new Date()));
                        }
                    }
                    activeAlerts.clear();
                    activeAlerts.addAll(current);
                    incidents.setVisibility(pending.isEmpty() ? View.GONE : View.VISIBLE);
                    StringBuilder message = new StringBuilder("SOS · Perlu diperiksa");
                    pending.forEach((id, time) -> message.append("\nID ").append(id).append(" · ").append(time)
                            .append(visible.contains(id) ? " · terpantau" : " · terakhir terdeteksi"));
                    incidents.setText(message);
                    status.setText("YOLO Pose · " + detections.size() + " orang" + (dark ? " · CAHAYA RENDAH" : ""));
                });
            }
        } catch (Exception error) {
            runOnUiThread(() -> status.setText("Deteksi gagal: " + error.getMessage()));
        } finally {
            image.close();
        }
    }

    private static int joint(int index) { return 6 + 3 * index; }

    private static List<float[]> decode(float[][] output) {
        List<float[]> candidates = new ArrayList<>();
        for (int index = 0; index < output[4].length; index++) {
            if (output[4][index] < .35f) continue;
            float centerX = output[0][index], centerY = output[1][index];
            float halfWidth = output[2][index]/2, halfHeight = output[3][index]/2;
            float[] row = new float[57];
            row[0] = centerX-halfWidth;
            row[1] = centerY-halfHeight;
            row[2] = centerX+halfWidth;
            row[3] = centerY+halfHeight;
            row[4] = output[4][index];
            for (int channel = 5; channel < 56; channel++) row[channel+1] = output[channel][index];
            candidates.add(row);
        }
        candidates.sort((first, second) -> Float.compare(second[4], first[4]));
        List<float[]> kept = new ArrayList<>();
        List<RectF> boxes = new ArrayList<>();
        for (float[] row : candidates) {
            RectF box = new RectF(row[0], row[1], row[2], row[3]);
            if (!hasBody(box,row) || boxes.stream().anyMatch(previous -> overlap(previous,box) > .55f)) continue;
            kept.add(row);
            boxes.add(box);
            if (kept.size() == 30) break;
        }
        return kept;
    }

    private static boolean visible(RectF box, float[] row, int index) {
        int offset = joint(index);
        return row[offset+2] >= .45f && box.contains(row[offset], row[offset+1]);
    }

    private static boolean hasBody(RectF box, float[] row) {
        float span = Math.max(4, .08f * Math.max(box.width(), box.height()));
        for (int shoulder = 5; shoulder <= 6; shoulder++) {
            if (!visible(box,row,shoulder)) continue;
            int other = 11 - shoulder;
            int hip = shoulder + 6;
            float shoulderY = row[joint(shoulder)+1];
            boolean head = false;
            for (int keypoint = 0; keypoint < 5; keypoint++) {
                head |= visible(box,row,keypoint) && shoulderY - row[joint(keypoint)+1] >= span;
            }
            boolean torso = visible(box,row,hip) && row[joint(hip)+1] - shoulderY >= span;
            boolean shoulders = visible(box,row,other) && Math.hypot(row[joint(other)]-row[joint(shoulder)],
                    row[joint(other)+1]-shoulderY) >= span;
            if ((head && shoulders) || (torso && (head || shoulders))) return true;
        }
        return false;
    }

    private static float overlap(RectF first, RectF second) {
        RectF intersection = new RectF(first);
        if (!intersection.intersect(second)) return 0;
        float area = intersection.width()*intersection.height();
        return area/(first.width()*first.height()+second.width()*second.height()-area);
    }

    private static final class Arm {
        final Deque<Long> cycles = new ArrayDeque<>();
        float anchor;
        long last, turn;
        int direction, reversals;

        int update(float[] row, int shoulder, int elbow, int wrist, long now) {
            int base = joint(shoulder), mid = joint(elbow), end = joint(wrist);
            double length = Math.hypot(row[base]-row[mid], row[base+1]-row[mid+1])
                    + Math.hypot(row[mid]-row[end], row[mid+1]-row[end+1]);
            if (row[base+2]<.55 || row[mid+2]<.55 || row[end+2]<.55) {
                return last != 0 && now-last<=350 ? level(now) : 0;
            }
            if (length<=0 || row[end+1]>=row[base+1]-.05*length) {
                last = 0;
                return 0;
            }
            float position = (float) ((row[end]-row[base])/length);
            if (last==0 || now-last>350 || now-turn>2500) {
                anchor=position; direction=reversals=0; turn=now;
            }
            last=now;
            if (Math.abs(position-anchor)>=.18f) {
                int next = position>anchor ? 1 : -1;
                if (next != direction) {
                    if (direction != 0 && ++reversals == 2) { cycles.add(now); reversals=0; }
                    direction=next; turn=now;
                }
                anchor=position;
            }
            return level(now);
        }

        private int level(long now) {
            while (!cycles.isEmpty() && now-cycles.peek()>10000) cycles.remove();
            if (cycles.size()>=5) return 4;
            if (cycles.size()>=3) return 3;
            return cycles.stream().filter(time -> now-time<=8000).count()>=2 ? 2 : 1;
        }
    }

    private static final class Person {
        final int id;
        final Arm left = new Arm(), right = new Arm();
        RectF box;
        long seen;
        int level;
        Person(int id) { this.id=id; }
    }

    private final class Overlay extends View {
        final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        List<Person> people = Collections.emptyList();
        float aspect = 1;
        Overlay() { super(MainActivity.this); }
        @Override protected void onDraw(Canvas canvas) {
            float width = Math.min(getWidth(), getHeight()*aspect);
            float height = width/aspect;
            float offsetX = (getWidth()-width)/2, offsetY = (getHeight()-height)/2;
            for (Person person : people) {
                RectF box = person.box;
                float left = offsetX+box.left*width, top = offsetY+box.top*height;
                paint.setColor(person.level>=2 ? 0xffff5559 : person.level==1 ? 0xffffd166 : 0xffa6d9c6);
                paint.setStrokeWidth(4);
                paint.setStyle(Paint.Style.STROKE);
                canvas.drawRect(left,top,offsetX+box.right*width,offsetY+box.bottom*height,paint);
                paint.setStyle(Paint.Style.FILL);
                paint.setTextSize(28);
                String label = switch (person.level) {
                    case 4 -> "SOS ALERT";
                    case 3 -> "POLA TERKONFIRMASI";
                    case 2 -> "KANDIDAT SOS";
                    case 1 -> "LENGAN TERANGKAT";
                    default -> "ORANG";
                };
                canvas.drawText("ID "+person.id+" · "+label,left,Math.max(30,top-6),paint);
            }
        }
    }

    @Override protected void onDestroy() {
        worker.execute(() -> {
            if (model != null) try { model.close(); } catch (OrtException ignored) {}
        });
        worker.shutdown();
        super.onDestroy();
    }
}
