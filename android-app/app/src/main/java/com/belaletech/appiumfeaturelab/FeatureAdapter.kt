package com.belaletech.appiumfeaturelab

import android.content.Intent
import android.content.res.ColorStateList
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.ImageView
import android.widget.TextView
import androidx.core.content.ContextCompat
import androidx.recyclerview.widget.RecyclerView

class FeatureAdapter : RecyclerView.Adapter<FeatureAdapter.Holder>() {
    private var items: List<Feature> = FeatureRegistry.all

    fun submit(list: List<Feature>) {
        items = list
        notifyDataSetChanged()
    }

    class Holder(v: View) : RecyclerView.ViewHolder(v) {
        val iconBg: View = v.findViewById(R.id.feature_icon_bg)
        val icon: ImageView = v.findViewById(R.id.feature_icon)
        val tag: TextView = v.findViewById(R.id.feature_tag)
        val title: TextView = v.findViewById(R.id.feature_title)
        val subtitle: TextView = v.findViewById(R.id.feature_subtitle)
    }

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int) =
        Holder(LayoutInflater.from(parent.context).inflate(R.layout.item_feature, parent, false))

    override fun getItemCount() = items.size

    override fun onBindViewHolder(h: Holder, position: Int) {
        val f = items[position]
        val ctx = h.itemView.context
        val color = ContextCompat.getColor(ctx, f.category.color)
        h.itemView.contentDescription = "tile_${f.id}"
        h.iconBg.backgroundTintList = ColorStateList.valueOf(color)
        h.icon.setImageResource(f.icon)
        h.tag.text = f.category.label
        h.tag.setTextColor(color)
        h.title.text = f.title
        h.subtitle.text = f.subtitle
        h.itemView.setOnClickListener { ctx.startActivity(Intent(ctx, f.screen)) }
    }
}
