package org.instantphoto.app

import android.Manifest
import android.content.ContentValues
import android.content.pm.PackageManager
import android.os.*
import android.provider.MediaStore
import android.util.Log
import android.view.Gravity
import android.widget.TextView
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.lifecycle.Lifecycle

class CaptureActivity : ComponentActivity() {
    private val start = SystemClock.elapsedRealtime()
    private val timer = Handler(Looper.getMainLooper())
    private var started = false
    private var done = false
    private val permission = registerForActivityResult(ActivityResultContracts.RequestPermission()) {
        if (!it) finishWith("Instant necesita permiso de cámara")
        else if (lifecycle.currentState == Lifecycle.State.RESUMED) shoot()
    }

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        if (state != null) {
            finish()
            return
        }
        setContentView(TextView(this).apply {
            gravity = Gravity.CENTER
            textSize = 22f
            text = "Instant\nCapturando foto…"
            setTextColor(0xFF55E5BE.toInt())
            setBackgroundColor(0xFF102335.toInt())
        })
        if (!hasPermission()) permission.launch(Manifest.permission.CAMERA)
    }

    private fun hasPermission() =
        checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED

    override fun onResume() {
        super.onResume()
        if (!isFinishing && hasPermission()) shoot()
    }

    private fun shoot() {
        if (started || done) return
        started = true
        timer.postDelayed({ finishWith("La cámara no ha respondido a tiempo") }, 10000)
        val provider = ProcessCameraProvider.getInstance(this)
        provider.addListener({
            if (done || isFinishing || isDestroyed) return@addListener
            try {
                val camera = ImageCapture.Builder()
                    .setCaptureMode(ImageCapture.CAPTURE_MODE_MINIMIZE_LATENCY)
                    .setTargetRotation(window.decorView.display.rotation)
                    .build()
                provider.get().bindToLifecycle(this, CameraSelector.DEFAULT_BACK_CAMERA, camera)
                val values = ContentValues().apply {
                    put(MediaStore.Images.Media.DISPLAY_NAME, "Instant_" + System.currentTimeMillis() + ".jpg")
                    put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")
                    put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/Instant")
                }
                val output = ImageCapture.OutputFileOptions.Builder(
                    contentResolver, MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values
                ).build()
                Log.i("Instant", "request_ms=" + (SystemClock.elapsedRealtime() - start))
                camera.takePicture(output, mainExecutor, object : ImageCapture.OnImageSavedCallback {
                    override fun onImageSaved(result: ImageCapture.OutputFileResults) {
                        if (done || isDestroyed) return
                        Log.i("Instant", "saved_ms=" + (SystemClock.elapsedRealtime() - start))
                        finishWith(null)
                    }
                    override fun onError(error: ImageCaptureException) {
                        Log.e("Instant", "capture", error)
                        finishWith("No se pudo guardar la foto")
                    }
                })
            } catch (e: Exception) {
                Log.e("Instant", "camera", e)
                finishWith("Cámara trasera no disponible")
            }
        }, mainExecutor)
    }

    private fun finishWith(error: String?) {
        if (done || isDestroyed) return
        done = true
        timer.removeCallbacksAndMessages(null)
        if (error != null) Toast.makeText(this, error, Toast.LENGTH_LONG).show()
        else getSystemService(Vibrator::class.java)?.vibrate(
            VibrationEffect.createOneShot(55, VibrationEffect.DEFAULT_AMPLITUDE)
        )
        finish()
    }

    override fun onStop() {
        super.onStop()
        if (started && !done) {
            done = true
            finish()
        }
    }

    override fun onDestroy() {
        timer.removeCallbacksAndMessages(null)
        super.onDestroy()
    }
}
