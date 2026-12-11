package com.belaletech.appiumfeaturelab

import android.os.Bundle
import android.widget.EditText
import android.widget.TextView

class LoginActivity : BaseActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setupScreen(R.layout.activity_login, "Login")
        val user = findViewById<EditText>(R.id.input_username)
        val pass = findViewById<EditText>(R.id.input_password)
        val result = findViewById<TextView>(R.id.login_result)
        findViewById<TextView>(R.id.btn_login).setOnClickListener {
            result.text = if (user.text.toString() == "admin" && pass.text.toString() == "admin123")
                "Welcome, admin!" else "Invalid username or password"
        }
    }
}
