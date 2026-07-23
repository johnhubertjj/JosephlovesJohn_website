"""Static content and shared constants for the main public site."""

from typing import TypedDict


class HeaderSocialLinkItem(TypedDict):
    """Typed representation of a rendered header social link."""

    href: str
    icon_class: str
    label: str


LEGAL_PAGE_CONTENT = {
    "privacy": {
        "title": "Privacy Policy",
        "eyebrow": "Privacy",
        "subtitle": "How JosephlovesJohn handles order, payment, and enquiry information on this site.",
        "sections": [
            {
                "heading": "Who this policy covers",
                "paragraphs": [
                    "This website sells digital music downloads directly to listeners, links to a "
                    "Fourthwall-hosted merch storefront, and lets visitors contact us.",
                    "The policy covers personal information collected through the website, direct-download "
                    "checkout flow, and contact forms.",
                ],
            },
            {
                "heading": "Information we collect",
                "bullets": [
                    "Direct-download customer and order details such as name, email address, purchased "
                    "tracks, totals, timestamps, and download entitlements.",
                    "Payment-related references such as Stripe Checkout Session IDs and Payment Intent IDs.",
                    "Messages you send through the contact form or support requests.",
                    "Technical data needed to keep the site secure and remember cart, recent-order, "
                    "and cookie preferences.",
                ],
            },
            {
                "heading": "How we use it",
                "bullets": [
                    "To process orders, verify payment, and provide download access.",
                    "To answer enquiries and support requests.",
                    "To maintain site security, prevent misuse, and keep records required for "
                    "accounting or legal obligations.",
                    "To send marketing only where you have actively opted in.",
                ],
            },
            {
                "heading": "Payments and third parties",
                "paragraphs": [
                    "Digital-download payments are processed through Stripe on Stripe-hosted checkout "
                    "pages. This website does not store full card details.",
                    "We share only the information needed to create, verify, and record a payment, "
                    "including your order reference, email address where available, and the items "
                    "being purchased.",
                    "Merch links open a Fourthwall-hosted storefront. Information you enter there is "
                    "provided directly to Fourthwall and its payment, production, and delivery partners "
                    "under their privacy terms. We may receive limited merch order or support information, "
                    "but this website does not receive or store your full card details.",
                ],
            },
            {
                "heading": "Retention and your choices",
                "paragraphs": [
                    "We keep order information for as long as needed to provide downloads, maintain "
                    "business records, and meet legal or tax obligations. Legacy customer-account records "
                    "may be retained where needed for those same purposes, although accounts are no longer offered.",
                    "You can contact us to request access, correction, or deletion of personal "
                    "information, subject to any records we must keep by law.",
                ],
            },
        ],
    },
    "cookies": {
        "title": "Cookies Policy",
        "eyebrow": "Cookies",
        "subtitle": "How this site uses essential cookies and optional third-party embeds.",
        "sections": [
            {
                "heading": "Essential cookies",
                "paragraphs": [
                    "This site uses essential cookies and similar storage to keep the shop working. "
                    "That includes remembering your cart and recent paid order, protecting forms with "
                    "CSRF tokens, and saving your cookie preference.",
                    "These cookies are needed for services you have asked for, so they load automatically.",
                ],
            },
            {
                "heading": "Optional cookies and embedded services",
                "paragraphs": [
                    "The mailing-list signup embed uses a third-party service. Optional cookies are "
                    "blocked until you allow them.",
                    "You can still use the direct signup link without enabling optional cookies on this site.",
                ],
            },
            {
                "heading": "Stripe and payment pages",
                "paragraphs": [
                    "When you continue to Stripe Checkout, you move to Stripe-hosted pages. Stripe "
                    "may use its own cookies and privacy controls under its own policies.",
                ],
            },
            {
                "heading": "Fourthwall merch pages",
                "paragraphs": [
                    "Merch purchases take place on Fourthwall-hosted pages. Fourthwall may use its own "
                    "cookies and privacy controls under its policies.",
                ],
            },
            {
                "heading": "Managing cookies",
                "paragraphs": [
                    "Use the cookie controls on this site to accept optional cookies or keep essential-only mode.",
                    "You can also clear cookies in your browser settings, though doing so may remove "
                    "your cart, recent-order access, and saved site preferences.",
                ],
            },
        ],
    },
    "terms": {
        "title": "Terms of Sale",
        "eyebrow": "Terms",
        "subtitle": "The basic terms that apply when you buy music downloads or merch from this website.",
        "sections": [
            {
                "heading": "What you are buying",
                "paragraphs": [
                    "Digital music downloads are sold directly through this website. Physical merch is "
                    "displayed here, but its product options and purchase are completed on Fourthwall.",
                    "Direct-download prices are shown in GBP. Fourthwall shows the applicable merch price, "
                    "delivery options, and any charges before you place that order.",
                ],
            },
            {
                "heading": "Checkout and payment",
                "paragraphs": [
                    "Digital-download orders use Stripe-hosted checkout. Payment must be confirmed before "
                    "download access is unlocked.",
                    "Merch orders use Fourthwall-hosted checkout. The product page and checkout there show "
                    "the current sizes, availability, currency, delivery options, and terms for that order.",
                    "Where VAT becomes applicable, checkout and order records should reflect the "
                    "price charged and any required tax treatment.",
                    "The mailing-list signup form is treated as an essential embedded service when "
                    "you choose to use it, because the provider needs cookies or similar storage to "
                    "render and submit the form correctly.",
                ],
            },
            {
                "heading": "Guest checkout and download access",
                "paragraphs": [
                    "Digital downloads are purchased without creating an account. Stripe collects the "
                    "customer details needed to confirm the order and send the receipt.",
                    "Download access is provided after payment confirmation on the success page and through "
                    "time-limited links in the confirmation email. Access may be limited if misuse, "
                    "fraud, or abuse is detected.",
                ],
            },
            {
                "heading": "Physical merch delivery",
                "paragraphs": [
                    "Fourthwall and its partners handle merch payment, production, shipping, and first-line "
                    "order support. Estimated delivery windows shown there are indicative and may change "
                    "after production starts.",
                    "For an address, production, delivery, return, or merch billing issue, use the support "
                    "details in your Fourthwall order confirmation. You can also contact us if you need help "
                    "identifying the right support route.",
                ],
            },
            {
                "heading": "Contact and support",
                "paragraphs": [
                    "If you have trouble receiving or using a download, contact us and we will "
                    "investigate and help put it right.",
                ],
            },
        ],
    },
    "refunds": {
        "title": "Refunds, Downloads, and Merch",
        "eyebrow": "",
        "subtitle": (
            "Important information about cancellation rights and support for digital music downloads and merch."
        ),
        "sections": [
            {
                "heading": "Immediate digital supply",
                "paragraphs": [
                    "By continuing to payment for a digital download, you confirm that supply should "
                    "begin immediately after payment is confirmed.",
                    "Once immediate supply begins, the usual 14-day cancellation right for distance "
                    "sales no longer applies to that digital content.",
                ],
            },
            {
                "heading": "When to contact us",
                "bullets": [
                    "A file does not download after payment confirmation.",
                    "A download is corrupted or materially not as described.",
                    "You were charged more than expected or experienced a duplicate payment for a direct download.",
                ],
            },
            {
                "heading": "How we handle issues",
                "paragraphs": [
                    "Where there is a genuine delivery, quality, or billing problem, we will review "
                    "the order and aim to provide a replacement, correction, or refund where "
                    "appropriate.",
                ],
            },
            {
                "heading": "Fourthwall merch orders",
                "paragraphs": [
                    "Returns, replacements, cancellations, and refunds for physical merch are handled through "
                    "the Fourthwall order-support process and the terms shown on its storefront. Start with "
                    "the support link in your Fourthwall order confirmation if an item is damaged, defective, "
                    "incorrect, late, or materially not as described.",
                    "This does not limit any consumer rights that apply to you by law. If you cannot resolve a "
                    "merch issue through the order-support process, contact us with the Fourthwall order reference.",
                ],
            },
        ],
    },
}

LEGAL_PAGE_ORDER = ("privacy", "cookies", "terms", "refunds")

SPOTIFY_SOCIAL_LINK: HeaderSocialLinkItem = {
    "href": "https://open.spotify.com/artist/27YZiLsfuwfBI5e4BZyTIi?si=rcYZFzPzSPCfartpPGM6gg",
    "icon_class": "icon brands fa-spotify",
    "label": "Spotify",
}
