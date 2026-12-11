package com.belaletech.appiumfeaturelab

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.view.LayoutInflater
import android.widget.LinearLayout
import android.widget.TextView

class AboutActivity : BaseActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setupScreen(R.layout.activity_about, "About")
        findViewById<TextView>(R.id.about_version).text =
            "Version ${BuildConfig.VERSION_NAME} (${BuildConfig.VERSION_CODE})"
        findViewById<TextView>(R.id.about_built_for).text =
            "Built for TestMu AI (formerly LambdaTest) Appium version regression"

        val rows = findViewById<LinearLayout>(R.id.about_rows)
        row(rows, "about_developer", "Developer", "Belal Ahmad", null)
        row(rows, "about_github", "GitHub", "github.com/belaletech", "https://github.com/belaletech")
        row(rows, "about_repo", "Repo", "belaletech/$REPO", "https://github.com/belaletech/$REPO")
        row(rows, "about_linkedin", "LinkedIn", "in/belaletech", "https://linkedin.com/in/belaletech")
    }

    private fun row(parent: LinearLayout, desc: String, label: String, value: String, url: String?) {
        val v = LayoutInflater.from(this).inflate(R.layout.item_about_row, parent, false)
        v.findViewById<TextView>(R.id.row_label).text = label
        v.findViewById<TextView>(R.id.row_value).apply {
            text = value
            contentDescription = desc
            if (url != null) setTextColor(getColor(R.color.brand_primary))
        }
        if (url != null) v.setOnClickListener { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) }
        parent.addView(v)
    }

    companion object { const val REPO = "Testmuai-appium-real-device-version-regression" }
}
