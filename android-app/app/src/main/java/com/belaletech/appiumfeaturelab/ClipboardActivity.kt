package com.belaletech.appiumfeaturelab

import android.content.ClipData
import android.content.ClipboardManager
import android.os.Bundle
import android.widget.EditText
import android.widget.TextView

class ClipboardActivity : BaseActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setupScreen(R.layout.activity_clipboard, "Clipboard")
        val cb = getSystemService(CLIPBOARD_SERVICE) as ClipboardManager
        val input = findViewById<EditText>(R.id.input_clipboard)
        val result = findViewById<TextView>(R.id.clipboard_result)
        findViewById<TextView>(R.id.btn_copy).setOnClickListener {
            cb.setPrimaryClip(ClipData.newPlainText("AppiumFeatureLab", input.text.toString()))
            result.text = "Copied: ${input.text}"
        }
        findViewById<TextView>(R.id.btn_paste).setOnClickListener {
            val text = cb.primaryClip?.getItemAt(0)?.coerceToText(this)?.toString().orEmpty()
            result.text = if (text.isEmpty()) "Clipboard: (empty)" else "Clipboard: $text"
        }
    }
}
