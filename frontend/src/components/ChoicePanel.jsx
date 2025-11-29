import { useState } from "react";

export default function ChoicePanel({ options, onChoice }) {
    const [selectedIndex, setSelectedIndex] = useState(null);

    const handleClick = (index) => {
        setSelectedIndex(index);
        // Small delay for visual feedback
        setTimeout(() => {
            onChoice(index);
        }, 150);
    };

    return (
        <div className="space-y-3">
            <p className="text-subtext0 text-sm mb-4">Choose your response:</p>
            {options.map((option, index) => (
                <button
                    key={index}
                    onClick={() => handleClick(index)}
                    disabled={selectedIndex !== null}
                    className={`
            choice-button flex items-start gap-4 animate-slide-up
            ${selectedIndex === index ? "bg-blue/20 border-blue" : ""}
            ${
                selectedIndex !== null && selectedIndex !== index
                    ? "opacity-50"
                    : ""
            }
          `}
                    style={{ animationDelay: `${index * 50}ms` }}>
                    <span className="flex-shrink-0 w-8 h-8 rounded-full bg-surface1 flex items-center justify-center text-sm font-bold text-blue">
                        {index + 1}
                    </span>
                    <span className="flex-1 pt-1">{option.text}</span>
                </button>
            ))}
        </div>
    );
}
