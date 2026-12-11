package com.belaletech.appiumfeaturelab

import android.Manifest
import android.content.pm.PackageManager
import android.os.Bundle
import android.view.View
import android.widget.ImageView
import android.widget.TextView
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.core.ImageProxy
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat

/** In-app camera (CameraX). TestMu AI image injection replaces what this camera sees. */
class CameraActivity : BaseActivity() {
    private var imageCapture: ImageCapture? = null
    private lateinit var result: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setupScreen(R.layout.activity_camera, "Camera")
        result = findViewById(R.id.camera_result)
        findViewById<TextView>(R.id.btn_capture).setOnClickListener { capture() }
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) {
            startCamera()
        } else {
            ActivityCompat.requestPermissions(this, arrayOf(Manifest.permission.CAMERA), 2)
        }
    }

    private fun startCamera() {
        val future = ProcessCameraProvider.getInstance(this)
        future.addListener({
            try {
                val provider = future.get()
                val preview = Preview.Builder().build().also {
                    it.setSurfaceProvider(findViewById<PreviewView>(R.id.camera_preview).surfaceProvider)
                }
                imageCapture = ImageCapture.Builder().build()
                val selector = if (provider.hasCamera(CameraSelector.DEFAULT_BACK_CAMERA))
                    CameraSelector.DEFAULT_BACK_CAMERA else CameraSelector.DEFAULT_FRONT_CAMERA
                provider.unbindAll()
                provider.bindToLifecycle(this, selector, preview, imageCapture)
                result.text = "Camera ready"
            } catch (e: Exception) {
                result.text = "Camera error: ${e.message}"
            }
        }, ContextCompat.getMainExecutor(this))
    }

    private fun capture() {
        val ic = imageCapture ?: run { result.text = "Camera not ready"; return }
        result.text = "Capturing..."
        ic.takePicture(ContextCompat.getMainExecutor(this), object : ImageCapture.OnImageCapturedCallback() {
            override fun onCaptureSuccess(image: ImageProxy) {
                val bmp = image.toBitmap()
                image.close()
                findViewById<ImageView>(R.id.captured_image).apply {
                    setImageBitmap(bmp); visibility = View.VISIBLE
                }
                result.text = "Photo captured: ${bmp.width}x${bmp.height}"
            }
            override fun onError(e: ImageCaptureException) {
                result.text = "Capture failed: ${e.message}"
            }
        })
    }

    override fun onRequestPermissionsResult(code: Int, perms: Array<out String>, grants: IntArray) {
        super.onRequestPermissionsResult(code, perms, grants)
        if (grants.firstOrNull() == PackageManager.PERMISSION_GRANTED) startCamera()
        else result.text = "Camera permission denied"
    }
}
