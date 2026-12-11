package com.belaletech.appiumfeaturelab

import android.content.Intent
import android.os.Bundle
import android.text.Editable
import android.text.TextWatcher
import android.widget.EditText
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.recyclerview.widget.GridLayoutManager
import androidx.recyclerview.widget.RecyclerView
import com.google.android.material.bottomnavigation.BottomNavigationView
import com.google.android.material.chip.Chip
import com.google.android.material.chip.ChipGroup

class MainActivity : AppCompatActivity() {
    private val adapter = FeatureAdapter()
    private var query = ""
    private var category: Category? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        findViewById<TextView>(R.id.home_feature_count).text = "${FeatureRegistry.all.size} features"

        val list = findViewById<RecyclerView>(R.id.feature_list)
        list.layoutManager = GridLayoutManager(this, 2)
        list.adapter = adapter

        buildChips(findViewById(R.id.category_chips))

        findViewById<EditText>(R.id.search_features).addTextChangedListener(object : TextWatcher {
            override fun afterTextChanged(s: Editable?) { query = s.toString().trim(); applyFilter() }
            override fun beforeTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) {}
            override fun onTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) {}
        })

        findViewById<BottomNavigationView>(R.id.bottom_nav).setOnItemSelectedListener { item ->
            if (item.itemId == R.id.nav_about) {
                startActivity(Intent(this, AboutActivity::class.java)); false
            } else true
        }
    }

    private fun buildChips(group: ChipGroup) {
        val options = listOf<Category?>(null) + Category.values().filter { c -> FeatureRegistry.all.any { it.category == c } }
        options.forEach { c ->
            val chip = Chip(this).apply {
                id = android.view.View.generateViewId()
                text = c?.label ?: "All"
                contentDescription = "chip_" + (c?.name?.lowercase() ?: "all")
                isCheckable = true
                isChecked = c == null
                setOnClickListener { category = c; applyFilter() }
            }
            group.addView(chip)
        }
    }

    private fun applyFilter() {
        adapter.submit(FeatureRegistry.all.filter { f ->
            (category == null || f.category == category) &&
                (query.isEmpty() || f.title.contains(query, true) || f.subtitle.contains(query, true))
        })
    }
}
