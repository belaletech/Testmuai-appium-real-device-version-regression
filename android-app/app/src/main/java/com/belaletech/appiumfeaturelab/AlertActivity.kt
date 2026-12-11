package com.belaletech.appiumfeaturelab

import android.os.Bundle
import android.widget.TextView
import com.google.android.material.dialog.MaterialAlertDialogBuilder

class AlertActivity : BaseActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setupScreen(R.layout.activity_alert, "Alert")
        val result = findViewById<TextView>(R.id.alert_result)
        findViewById<TextView>(R.id.btn_show_alert).setOnClickListener {
            MaterialAlertDialogBuilder(this)
                .setTitle("Delete item?")
                .setMessage("This is a test alert from AppiumFeatureLab.")
                .setPositiveButton("OK") { _, _ -> result.text = "You pressed OK" }
                .setNegativeButton("Cancel") { _, _ -> result.text = "You pressed Cancel" }
                .setCancelable(false)
                .show()
        }
    }
}
