package com.belaletech.appiumfeaturelab

import android.annotation.SuppressLint
import android.graphics.Rect
import android.os.Bundle
import android.view.MotionEvent
import android.view.View
import android.widget.ArrayAdapter
import android.widget.ListView
import android.widget.TextView

class GesturesActivity : BaseActivity() {
    @SuppressLint("ClickableViewAccessibility")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setupScreen(R.layout.activity_gestures, "Gestures")
        val result = findViewById<TextView>(R.id.gesture_result)

        // Long press
        findViewById<View>(R.id.long_press_target).setOnLongClickListener {
            result.text = "Long press detected"; true
        }

        // Scroll list: Item 1 .. Item 100
        val items = (1..100).map { "Item $it" }
        val list = findViewById<ListView>(R.id.gesture_list)
        list.adapter = ArrayAdapter(this, android.R.layout.simple_list_item_1, items)
        list.setOnItemClickListener { _, _, pos, _ -> result.text = "Clicked ${items[pos]}" }

        // Drag and drop (plain touch events, so any W3C pointer action works)
        val source = findViewById<View>(R.id.drag_source)
        val target = findViewById<View>(R.id.drop_target)
        var dx = 0f
        var dy = 0f
        source.setOnTouchListener { v, e ->
            when (e.actionMasked) {
                MotionEvent.ACTION_DOWN -> { dx = v.x - e.rawX; dy = v.y - e.rawY }
                MotionEvent.ACTION_MOVE -> { v.x = e.rawX + dx; v.y = e.rawY + dy }
                MotionEvent.ACTION_UP -> {
                    val s = Rect(); v.getGlobalVisibleRect(s)
                    val t = Rect(); target.getGlobalVisibleRect(t)
                    if (t.contains(s.centerX(), s.centerY())) {
                        result.text = "Dropped on target"
                        (target as TextView).text = "Dropped!"
                    } else {
                        result.text = "Dropped outside"
                    }
                }
            }
            true
        }
    }
}
