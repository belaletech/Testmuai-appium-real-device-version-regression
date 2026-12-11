package com.belaletech.appiumfeaturelab

import androidx.appcompat.app.AppCompatActivity

/** Shows a back arrow in the purple action bar on every feature screen. */
open class BaseActivity : AppCompatActivity() {
    protected fun setupScreen(layout: Int, title: String) {
        setContentView(layout)
        supportActionBar?.title = title
        supportActionBar?.setDisplayHomeAsUpEnabled(true)
    }

    override fun onSupportNavigateUp(): Boolean {
        finish()
        return true
    }
}
