package com.belaletech.appiumfeaturelab

import android.os.Bundle
import android.widget.TextView
import android.widget.Toast

class ToastActivity : BaseActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setupScreen(R.layout.activity_toast, "Toast")
        findViewById<TextView>(R.id.btn_show_toast).setOnClickListener {
            Toast.makeText(this, "Hello from AppiumFeatureLab toast", Toast.LENGTH_LONG).show()
            findViewById<TextView>(R.id.toast_result).text = "Toast shown"
        }
    }
}
