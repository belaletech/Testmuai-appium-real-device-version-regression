package com.belaletech.appiumfeaturelab

import android.os.Bundle
import android.widget.TextView
import androidx.biometric.BiometricManager
import androidx.biometric.BiometricManager.Authenticators.BIOMETRIC_WEAK
import androidx.biometric.BiometricPrompt
import androidx.core.content.ContextCompat

class BiometricActivity : BaseActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setupScreen(R.layout.activity_biometric, "Biometric")
        val result = findViewById<TextView>(R.id.biometric_result)
        findViewById<TextView>(R.id.btn_authenticate).setOnClickListener {
            val can = BiometricManager.from(this).canAuthenticate(BIOMETRIC_WEAK)
            if (can != BiometricManager.BIOMETRIC_SUCCESS) {
                result.text = "Biometric not available (code $can)"
                return@setOnClickListener
            }
            val prompt = BiometricPrompt(this, ContextCompat.getMainExecutor(this),
                object : BiometricPrompt.AuthenticationCallback() {
                    override fun onAuthenticationSucceeded(r: BiometricPrompt.AuthenticationResult) {
                        result.text = "Authentication succeeded"
                    }
                    override fun onAuthenticationFailed() {
                        result.text = "Authentication failed"
                    }
                    override fun onAuthenticationError(code: Int, msg: CharSequence) {
                        result.text = "Authentication error: $msg"
                    }
                })
            prompt.authenticate(
                BiometricPrompt.PromptInfo.Builder()
                    .setTitle("AppiumFeatureLab")
                    .setSubtitle("Confirm your fingerprint")
                    .setNegativeButtonText("Cancel")
                    .setAllowedAuthenticators(BIOMETRIC_WEAK)
                    .build()
            )
            result.text = "Waiting for biometric"
        }
    }
}
